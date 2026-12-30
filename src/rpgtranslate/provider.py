"""Explicit API and Codex connections. No redirects or fallback providers."""

import hashlib
import json
import math
import os
import re
import urllib.error
import urllib.request
import http.client
import tempfile
import socket
import time
from collections import deque
import threading
from contextlib import contextmanager
from dataclasses import dataclass, asdict
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit


class Fault(ValueError):
    """Sanitized operational error."""


class Retry(Fault):
    """A retry may succeed."""


class Transient(Retry):
    """An unavailable gateway or temporary transport problem."""


class RateLimited(Transient):
    """A temporary provider limit with an optional absolute UTC reset timestamp."""

    def __init__(self, message="Provider rate limit", reset_at=None, *, rejected=True):
        super().__init__(message)
        self.reset_at = reset_at
        self.rejected = rejected


def retry_at(value, now=None):
    """Parse Retry-After (seconds or HTTP date). Reject ambiguous/past dates."""
    now = time.time() if now is None else now
    value = str(value or "").strip()
    if re.fullmatch(r"\d{1,10}(?:\.\d+)?", value):
        return now + float(value)
    if value:
        try:
            dt = parsedate_to_datetime(value)
            if dt.tzinfo and dt.timestamp() > now:
                return dt.timestamp()
        except (ValueError, OverflowError, TypeError, OSError):
            pass
    return None


def reset_timestamp(value, now=None):
    """Read an explicit absolute Unix reset time in seconds or milliseconds."""
    now = time.time() if now is None else now
    try:
        stamp = float(value)
        if stamp >= 1e12:
            stamp /= 1000
        if math.isfinite(stamp) and now < stamp < 1e10:
            return stamp
    except (ValueError, TypeError, OverflowError):
        pass
    return None


def reset_duration(value, now=None):
    """Parse explicit duration hints such as 2m10s or 500ms."""
    value = str(value or "").strip().lower()
    if not 0 < len(value) <= 64:
        return None
    total = 0
    units = {"d": 86400, "h": 3600, "m": 60, "s": 1, "ms": 0.001}
    while value:
        match = re.match(
            r"(\d{1,8}(?:\.\d+)?)\s*(ms|d(?:ays?)?|h(?:ours?|rs?)?|m(?:in(?:ute)?s?)?|s(?:ec(?:ond)?s?)?)",
            value,
        )
        if not match:
            return None
        kind = match[2]
        total += float(match[1]) * units["ms" if kind == "ms" else kind[0]]
        value = value[match.end() :].strip()
    return (time.time() if now is None else now) + total


def http_failure(status, headers, body=b""):
    """Only return local messages. An error response may contain private data."""
    message = f"Provider HTTP {status}"
    if status not in (429, 503):
        return (Transient if status in (408, 409, 425) or status >= 500 else Fault)(
            message
        )
    fields = {k.lower(): v for k, v in (headers or {}).items()}
    now = time.time()
    reset = retry_at(fields.get("retry-after"), now)
    if reset is None:
        stamp = fields.get("x-ratelimit-reset")
        reset = reset_timestamp(stamp, now) or reset_duration(stamp, now)
    if reset is None and fields.get("retry-after-ms"):
        reset = reset_duration(fields["retry-after-ms"] + "ms", now)
    if reset is None and status == 429:
        delays = [
            reset_duration(fields.get("x-ratelimit-reset-" + limit), now)
            for limit in ("requests", "tokens")
            if fields.get("x-ratelimit-remaining-" + limit, "0") == "0"
        ]
        reset = max((stamp for stamp in delays if stamp), default=None)
    if status == 503 and not reset:
        return Transient(message)
    try:
        error = json.loads(body).get("error")
    except (ValueError, TypeError, AttributeError, RecursionError):
        error = None
    if isinstance(error, dict):
        if reset is None:
            reset = reset_timestamp(error.get("resets_at", error.get("reset_at")), now)
        if reset is None:
            reset = retry_at(error.get("resets_in_seconds"), now)
        if any(
            error.get(field) in ("billing_hard_limit_reached", "insufficient_balance")
            for field in ("code", "type")
        ):
            return Fault("Provider spending limit reached")
        if not reset and any(
            error.get(field)
            in (
                "insufficient_quota",
                "usage_limit_reached",
                "quota_exceeded",
            )
            for field in ("code", "type")
        ):
            return Fault("Provider quota exhausted without a reset time")
    return RateLimited(message, reset, rejected=status == 429)


def response_failure(status, response):
    # Keep the reset headers even if the provider closes an error response early.
    try:
        body = response.read(16384) if status == 429 else b""
    except (OSError, http.client.HTTPException):
        body = b""
    return http_failure(status, response.headers, body)


class Truncated(Retry):
    """The provider ran out of completion tokens."""


class Protocol(Retry):
    """The reply cannot be safely mapped to the requested rows."""


def available_models(models):
    """Keep providers that list IDs without reporting load status usable."""
    if not models:
        raise Fault("No models listed by the provider.")
    available = [m for m in models if m.get("loaded") is not False]
    if not available:
        raise Fault("No model loaded.")
    return available


def automatic_choice(available):
    choices = [m for m in available if m.get("loaded")] or available
    return choices[0] if len(choices) == 1 else None


class RunControl(threading.Event):
    """Own only this run's connections. Never stop a process or a shared server."""

    def __init__(self):
        super().__init__()
        self.lock = threading.Lock()
        self.sockets = set()
        self.processes = 0
        self.ready = threading.Event()
        self.ready.set()
        self.history = deque(maxlen=24)
        self.batch_sizes = deque(maxlen=24)
        self.gaps = deque(maxlen=24)
        self.inflight = 0
        self.last_end = None

    @contextmanager
    def translation_request(self, count):
        with self.lock:
            if not self.inflight and self.last_end is not None:
                self.gaps.append(time.monotonic() - self.last_end)
            self.inflight += 1
            self.batch_sizes.append(count)
        try:
            yield
        finally:
            with self.lock:
                self.inflight -= 1
                if not self.inflight:
                    self.last_end = time.monotonic()

    def batch_stats(self):
        with self.lock:
            return list(self.batch_sizes), list(self.gaps)

    def record(self, elapsed, response):
        timings = response.get("timings")
        speed = (
            timings.get("predicted_per_second") if isinstance(timings, dict) else None
        )
        if type(speed) not in (int, float) or not 0 < speed <= 1e8:
            speed = None
        with self.lock:
            self.history.append((elapsed, speed))

    def telemetry(self):
        with self.lock:
            return len(self.sockets) + self.processes, list(self.history)

    @contextmanager
    def watch_process(self):
        # The subprocess owner checks this event and terminates only its child.
        with self.lock:
            if self.is_set():
                raise Fault("Stopped")
            self.processes += 1
        try:
            yield
        finally:
            with self.lock:
                self.processes -= 1

    def set(self):
        super().set()
        self.ready.set()
        with self.lock:
            for sock in self.sockets:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    @contextmanager
    def watch(self, sock):
        with self.lock:
            if self.is_set():
                raise Fault("Stopped")
            self.sockets.add(sock)
        try:
            yield
        finally:
            with self.lock:
                self.sockets.discard(sock)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def state_path():
    path = (
        Path(
            os.environ.get(
                "RPGTRANSLATE_HOME", Path.home() / ".local" / "share" / "rpgtranslate"
            )
        )
        .expanduser()
        .absolute()
    )
    if path.is_symlink():
        raise Fault("Refusing a symlinked state directory")
    return path.resolve()


def home():
    path = state_path()
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or (
        os.name == "posix"
        and (path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077)
    ):
        raise Fault("State directory must be private (owner only, chmod 700)")
    return path


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    os.replace(tmp, path)


@dataclass
class Profile:
    url: str = "http://127.0.0.1:8080/v1"
    model: str = ""
    key_env: str = ""
    strata_profile: str = ""
    context: int = 0
    temperature: float = 0.2
    concurrency: int = 2
    timeout: float = 120
    batch: int = 10
    max_tokens: int = 2048
    auto_tokens: bool = True
    retries: int = 3
    backoff: float = 1.0
    input_price: float | None = None
    output_price: float | None = None
    thinking: bool = False
    width: int = 52
    token_budget: int = 0
    adaptive: bool = False
    adapter: str = "api"

    def validate(self):
        if self.adapter != "api":
            raise Fault("Unknown provider adapter")
        u = urlsplit(self.url)
        if (
            u.scheme not in ("http", "https")
            or not u.hostname
            or u.username is not None
            or u.query
            or u.fragment
        ):
            raise Fault("Use a base URL without credentials, query or fragment")
        if self.strata_profile and (
            u.hostname not in ("localhost", "127.0.0.1", "::1") or self.key_env
        ):
            raise Fault(
                "Strata instance credentials require a loopback endpoint and no key variable"
            )
        if self.key_env and not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", self.key_env):
            raise Fault("Expected an environment variable name")
        return self.validate_limits()

    def validate_limits(self):
        if type(self.adaptive) is not bool:
            raise Fault("Expected automatic speed to be on or off")
        for key, low, high in (
            ("concurrency", 1, 32),
            ("batch", 1, 128),
            ("max_tokens", 32, 131072),
            ("retries", 0, 12),
            ("backoff", 0, 120),
            ("timeout", 0.1, 3600),
            ("temperature", 0, 2),
            ("context", 0, 10000000),
            ("width", 8, 512),
            ("token_budget", 0, 10**12),
            ("input_price", 0, 10**6),
            ("output_price", 0, 10**6),
        ):
            value = getattr(self, key)
            if value is not None and not low <= value <= high:
                raise Fault(f"{key} outside allowed range {low}..{high}")
        return self

    def key(self):
        if self.strata_profile:
            try:
                instance = json.loads(
                    Path(self.strata_profile).expanduser().read_text()
                )
                key = json.loads(Path(instance["source_config"]).read_text()).get(
                    "api_key", ""
                )
                return key if key and key.lower() != "none" else ""
            except Exception:
                raise Fault("Cannot read Strata instance credentials") from None
        if self.key_env and not os.getenv(self.key_env):
            raise Fault("Configured API key variable is unset")
        return os.getenv(self.key_env, "")

    def _interruptible(self, control, route, body, headers):
        # Keep a reference to the actual socket even if getresponse() detaches it.
        # Direct connections retain certificate checks, no proxies and no redirects.
        url = urlsplit(self.url)
        cls = (
            http.client.HTTPSConnection
            if url.scheme == "https"
            else http.client.HTTPConnection
        )
        conn = cls(url.hostname, url.port, timeout=min(self.timeout, 10))
        try:
            if control.is_set():
                raise Fault("Stopped")
            conn.connect()
            conn.sock.settimeout(self.timeout)
            with control.watch(conn.sock):
                conn.request(
                    "GET" if body is None else "POST",
                    url.path.rstrip("/") + route,
                    body,
                    headers,
                )
                with conn.getresponse() as response:
                    if not 200 <= response.status < 300:
                        raise response_failure(response.status, response)
                    return response.read(4 * 1024**2 + 1)
        finally:
            conn.close()

    def request(self, route, payload=None):
        key = self.key()
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if key and not re.fullmatch("[!-~]+", key):
            raise Fault("Invalid API key format")
        if key:
            headers["Authorization"] = "Bearer " + key
        body = (
            None
            if payload is None
            else json.dumps(payload, ensure_ascii=False).encode()
        )
        try:
            control = getattr(self, "_control", None)
            if control is not None:
                data = self._interruptible(control, route, body, headers)
            else:
                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({}), NoRedirect()
                )
                req = urllib.request.Request(
                    self.url.rstrip("/") + route, body, headers
                )
                with opener.open(req, timeout=self.timeout) as response:
                    data = response.read(4 * 1024**2 + 1)
            if len(data) > 4 * 1024**2:
                raise Retry("Oversized response")
            parsed = json.loads(data)
            if not isinstance(parsed, dict):
                raise Retry("Expected provider object")
            return parsed
        except urllib.error.HTTPError as e:
            with e:
                raise response_failure(e.code, e) from None
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
            raise Transient("Invalid response, timeout or connection failure") from None
        except Fault:
            raise
        except (ValueError, RecursionError):
            raise Fault("Invalid provider address, header or response") from None

    def models(self):
        result = []
        response = self.request("/models")
        for m in response.get("data") or []:
            if isinstance(m, dict) and isinstance(m.get("id"), str) and m["id"].strip():
                meta = m.get("meta") or {}
                limit = (
                    m.get("context_length")
                    or m.get("max_model_len")
                    or (meta.get("n_ctx") if isinstance(meta, dict) else 0)
                )
                status = m.get("status")
                if isinstance(status, dict):
                    status = status.get("value")
                loaded = None
                if (
                    response.get("loaded") is False
                    or m.get("loaded") is False
                    or status == "unloaded"
                ):
                    loaded = False
                elif m.get("loaded") is True or status == "loaded":
                    loaded = True
                result.append(
                    dict(
                        id=m["id"],
                        context=limit if isinstance(limit, int) and limit > 0 else 0,
                        loaded=loaded,
                    )
                )
        return result

    def check_model(self):
        try:
            models = self.models()
        except Fault as exc:
            if self.model and str(exc) in ("Provider HTTP 404", "Provider HTTP 405"):
                self.resolve()
                return "unsupported"
            raise
        self.resolve(models)
        return "verified"

    def resolve(self, models=None):
        if models is None and self.model:
            # An explicit ID can be used when discovery is unsupported (404/405).
            self.context = self.context or 8192
            return self
        if models is None:
            models = self.models()
        available = available_models(models)
        if self.model:
            match = next((m for m in models if m["id"] == self.model), None)
            if not match:
                raise Fault("Selected model is absent from the provider list")
            if match.get("loaded") is False:
                raise Fault("The selected model is not loaded.")
        else:
            match = automatic_choice(available)
            if match is None:
                raise Fault("Multiple models listed. Select a model explicitly.")
            self.model = match["id"]
        if match["context"]:
            self.context = min(self.context or match["context"], match["context"])
        self.context = self.context or 8192
        return self

    def complete(self, messages, account):
        self.finish_reason = None
        payload = dict(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=min(self.max_tokens, self.context // 2),
            stream=False,
        )
        if self.thinking:
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        start = time.monotonic()
        result = self.request("/chat/completions", payload)
        if hasattr(self, "_control"):
            self._control.record(time.monotonic() - start, result)
        usage = result.get("usage")
        try:
            c = result["choices"][0]
            reason = c.get("finish_reason") if isinstance(c, dict) else None
            # Never echo arbitrary provider metadata into the report or retry prompt.
            self.finish_reason = (
                reason
                if reason
                in (
                    None,
                    "stop",
                    "eos",
                    "end_turn",
                    "length",
                    "max_tokens",
                    "content_filter",
                    "tool_calls",
                )
                else "other"
            )
            answer = c["message"]["content"]
            if not isinstance(answer, str):
                raise TypeError
        except (KeyError, TypeError, IndexError):
            account(usage, messages, "")
            if self.finish_reason in ("length", "max_tokens"):
                raise Truncated("Completion token limit reached") from None
            raise Protocol("Missing assistant content") from None
        account(usage, messages, answer)
        if self.finish_reason in ("length", "max_tokens"):
            raise Truncated("Completion token limit reached")
        if self.finish_reason not in (None, "stop", "eos", "end_turn"):
            raise Retry("Incomplete model response")
        return answer


def astra_profile(**overrides):
    from .astra import Astra

    return Astra(**overrides).validate()


def from_options(options):
    if options.get("adapter", "api") == "codex":
        return astra_profile(**options)
    return Profile(**options).validate()


def profile_identity(profile):
    """Bind recovery to the chosen provider, model and credential. Never persist keys."""
    profile.validate()
    if profile.adapter == "codex":
        from .astra import login_identity

        credential = login_identity()
    else:
        credential = profile.key()
    binding = (
        profile.adapter,
        profile.url,
        profile.model,
        profile.key_env,
        profile.strata_profile,
        credential,
    )
    return hashlib.sha256(json.dumps(binding).encode()).hexdigest()


def profiles():
    p = home() / "profiles.json"
    return json.loads(p.read_text()) if p.exists() else {}


def configure(name, options):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,48}", name):
        raise Fault("Invalid profile name")
    saved = profiles()
    current = saved.get(name, {})
    options = {k: v for k, v in options.items() if v is not None}
    if "adapter" in options and options["adapter"] != current.get("adapter", "api"):
        current = {}
    elif options.get("url") and options["url"] != current.get("url"):
        if current.get("adapter") == "codex":
            raise Fault(
                "Select the API adapter explicitly before changing the Codex endpoint."
            )
        current = {}
    entry = from_options(current | options)
    saved[name] = asdict(entry)
    atomic(home() / "profiles.json", json.dumps(saved, indent=2).encode())
    return dict(profile=name, configured=True)


def load(name):
    saved = profiles()
    if name not in saved and name != "strata":
        raise Fault("Unknown profile")
    return from_options(saved.get(name, {}))

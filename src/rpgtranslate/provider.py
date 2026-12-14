"""OpenAI-compatible inference. No redirects, implicit proxies, or fallback hosts."""

import json
import os
import re
import urllib.error
import urllib.request
import http.client
import tempfile
from dataclasses import dataclass, asdict
from pathlib import Path
from urllib.parse import urlsplit


class Fault(ValueError):
    """Sanitized operational error."""


class Retry(Fault):
    """A retry may succeed."""


class Transient(Retry):
    """An unavailable gateway or temporary transport problem."""


class Truncated(Retry):
    """The provider ran out of completion tokens."""


class Protocol(Retry):
    """The reply cannot be safely mapped to the requested rows."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def state_path():
    path = (
        Path(
            os.environ.get(
                "RPGTRANSLATE_HOME",
                Path.home() / ".local" / "share" / "rpgtranslate-desktop",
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

    def validate(self):
        u = urlsplit(self.url)
        if (
            u.scheme not in ("http", "https")
            or not u.hostname
            or u.username is not None
            or u.query
            or u.fragment
        ):
            raise Fault("Use a base URL without credentials, query or fragment")
        if self.key_env and not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", self.key_env):
            raise Fault("Expected an environment variable name")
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
        if self.key_env and not os.getenv(self.key_env):
            raise Fault("Configured API key variable is unset")
        return os.getenv(self.key_env, "")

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
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}), NoRedirect()
        )
        try:
            req = urllib.request.Request(self.url.rstrip("/") + route, body, headers)
            with opener.open(req, timeout=self.timeout) as response:
                data = response.read(4 * 1024**2 + 1)
                if len(data) > 4 * 1024**2:
                    raise Retry("Oversized response")
                parsed = json.loads(data)
                if not isinstance(parsed, dict):
                    raise Retry("Expected provider object")
                return parsed
        except urllib.error.HTTPError as e:
            e.close()
            cls = (
                Transient if e.code in (408, 409, 425, 429) or e.code >= 500 else Fault
            )
            raise cls(f"Provider HTTP {e.code}") from None
        except (OSError, http.client.HTTPException, UnicodeError, json.JSONDecodeError):
            raise Transient("Invalid response, timeout or connection failure") from None
        except Fault:
            raise
        except (ValueError, RecursionError):
            raise Fault("Invalid provider address, header or response") from None

    def models(self):
        result = []
        for m in self.request("/models").get("data") or []:
            if isinstance(m, dict) and isinstance(m.get("id"), str):
                meta = m.get("meta") or {}
                limit = (
                    m.get("context_length")
                    or m.get("max_model_len")
                    or (meta.get("n_ctx") if isinstance(meta, dict) else 0)
                )
                result.append(
                    dict(
                        id=m["id"],
                        context=limit if isinstance(limit, int) and limit > 0 else 0,
                        loaded=(m.get("status") or {}) == {"value": "loaded"}
                        or isinstance(m.get("status"), dict)
                        and m["status"].get("value") == "loaded",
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
        if self.model and models is not None:
            match = next((m for m in models if m["id"] == self.model), None)
            if not match:
                raise Fault("Selected model is absent from the provider list")
            if match["context"]:
                self.context = min(self.context or match["context"], match["context"])
        if not self.model:
            if models is None:
                models = self.models()
            choices = [m for m in models if m["loaded"]] or models
            if len(choices) != 1:
                raise Fault(
                    "Select a model explicitly when discovery returns zero or multiple candidates"
                )
            m = choices[0]
            self.model = m["id"]
            if m["context"]:
                self.context = min(self.context or m["context"], m["context"])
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
        result = self.request("/chat/completions", payload)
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


def profiles():
    p = home() / "profiles.json"
    return json.loads(p.read_text()) if p.exists() else {}


def configure(name, options):
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,48}", name):
        raise Fault("Invalid profile name")
    saved = profiles()
    current = saved.get(name, {})
    if options.get("url") and options["url"] != current.get("url"):
        current = {}
    entry = Profile(**(current | options)).validate()
    saved[name] = asdict(entry)
    atomic(home() / "profiles.json", json.dumps(saved, indent=2).encode())
    return dict(profile=name, configured=True)


def load(name):
    saved = profiles()
    if name not in saved and name != "local":
        raise Fault("Unknown profile")
    return Profile(**saved.get(name, {})).validate()

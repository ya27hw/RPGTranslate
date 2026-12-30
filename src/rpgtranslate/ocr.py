"""Optional OCR sidecars. Rerun the same command to resume a failed job."""

import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from . import jobs, pipeline, provider, text
from .base import Document, Unit


class _ImageJob:
    """Keep validated lines and usage in one private, atomic checkpoint."""

    def __init__(self, path, identity, source, args):
        self.path = path
        if path.exists():
            self.state = jobs.read(path)
            if self.state.get("signature") != identity:
                raise provider.Fault(
                    "OCR input, options or provider changed. Choose a new output path"
                )
        else:
            self.state = dict(
                signature=identity,
                input=str(args.path.resolve()),
                engine="ocr",
                language=source,
                options=dict(target=args.target, style=args.style, fresh=True),
                requests=0,
                input_tokens=0,
                output_tokens=0,
                estimated_usage=False,
                cost_usd=None,
                errors=[],
                rows={},
            )
            self.save()
        self.locations = {}

    def saved(self, rows, fresh):
        return {k: v for k, v in self.state["rows"].items() if k in rows}

    def store(self, key, value):
        # The pipeline holds its lock through store() and the following save().
        self.state["rows"][key] = value

    def save(self):
        jobs.write(self.path, self.state)

    def check_cancel(self):
        """OCR runs synchronously and receives KeyboardInterrupt directly."""

    def analysis(self, terms, characters, group, build_keys):
        """A single image has neither a terminology database nor named speakers."""
        return build_keys()


def _publish(out, rows):
    # An exclusive hard link publishes the complete file without replacing a
    # destination that appeared during inference. Both paths share a filesystem.
    with tempfile.NamedTemporaryFile(dir=out.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        with tmp.open("wb") as stream:
            stream.write(json.dumps(rows, ensure_ascii=False, indent=2).encode())
            stream.flush()
            os.fsync(stream.fileno())
        os.link(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def translate_image(a):
    path = a.path.resolve(strict=True)
    out = a.output or path.with_suffix(path.suffix + ".translation.json")
    if (
        out.is_symlink()
        or out.exists()
        or not out.parent.is_dir()
        or out.resolve().is_relative_to(provider.state_path())
        or not re.fullmatch(r"[a-zA-Z0-9_+]+", a.ocr_lang)
        or not path.is_file()
    ):
        raise ValueError(
            "Choose a new sidecar path and a supported image and OCR language"
        )
    out = out.resolve()
    with path.open("rb") as f:
        data = f.read(12 * 1024**2 + 1)
    if len(data) > 12 * 1024**2 or not data.startswith(
        (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
    ):
        raise ValueError("Expected a PNG or JPEG image up to 12 MiB")
    proc = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", a.ocr_lang],
        input=data,
        capture_output=True,
        timeout=60,
        check=True,
    )
    lines = [s for s in proc.stdout.decode().splitlines() if s.strip()]
    if not lines or len(lines) > 200 or any(len(line) > 4096 for line in lines):
        raise ValueError("No text or excessive OCR output")
    source = a.source or text.detect(" ".join(lines))
    profile = provider.load(a.profile)
    identity = pipeline.key(
        str(path),
        hashlib.sha256(data).hexdigest(),
        lines,
        source,
        a.ocr_lang,
        a.target,
        a.style,
        a.profile,
        profile.url,
        profile.key_env,
        profile.strata_profile,
        profile.model,
        profile.width,
    )
    checkpoint = provider.home() / ("ocr-" + pipeline.key(str(out)) + ".json")
    with jobs.exclusive(checkpoint.with_suffix(".lock")):
        job = _ImageJob(checkpoint, identity, source, a)
        profile.check_model()
        if job.state.get("model", profile.model) != profile.model:
            raise provider.Fault("OCR model changed. Choose a new output path")
        job.state["model"] = profile.model
        job.save()
        units = [
            Unit(str(i), line, "ocr", f"Image line {i + 1}", limit=256)
            for i, line in enumerate(lines)
        ]

        # The output is a JSON array, never an edited image.
        def render(changes):
            return json.dumps(
                [dict(original=u.text, translation=changes[u.key]) for u in units],
                ensure_ascii=False,
                indent=2,
            ).encode()

        doc = Document(units, render)
        try:
            changes = pipeline.translate(job, {"image": doc}, profile)["image"]
        except provider.Fault as exc:
            raise provider.Fault(
                f"{exc}. Rerun the same OCR command to resume. "
                f"Requests {job.state['requests']}, tokens "
                f"{job.state['input_tokens'] + job.state['output_tokens']}"
            ) from None
        _publish(out, json.loads(doc.render(changes)))
        checkpoint.unlink(missing_ok=True)
        usage = {
            k: job.state[k]
            for k in (
                "requests",
                "input_tokens",
                "output_tokens",
                "estimated_usage",
                "cost_usd",
                "model",
                "uncertain_tokens",
            )
        }
        return dict(output=str(out), lines=len(lines), **usage)

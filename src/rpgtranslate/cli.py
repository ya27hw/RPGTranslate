"""Command line and stable machine output."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from . import games, jobs, provider, text


def parser():
    p = argparse.ArgumentParser(
        prog="rpgtranslate",
        description="Translate accessible RPG Maker data into a new copy.",
    )
    p.add_argument("--version", action="version", version="%(prog)s 1.0.0rc14")
    p.add_argument(
        "--json", action="store_true", help="Machine-readable output (any position)"
    )
    subs = p.add_subparsers(dest="action", required=True)
    for name, desc in {
        "configure": "Create or update a named profile",
        "profiles": "List configured profiles",
        "install-skills": "Install offline agent skills for translation and review",
        "doctor": "Check local dependencies and live model selection",
        "models": "List available models",
        "find": "Discover games beneath an authorized directory",
        "detect": "Identify an engine",
        "inspect": "Count editable locations and warnings",
        "translate": "Translate to a separate directory",
        "jobs": "List local jobs",
        "status": "Show progress",
        "report": "Show coverage and diagnostics",
        "resume": "Continue a stopped job",
        "repair": "Retry unresolved rows and validation",
        "export": "Export saved rows offline without contacting the provider",
        "cancel": "Request cancellation",
        "validate": "Recheck the exported file inventory",
        "ocr": "Extract and translate a single image into a text sidecar",
    }.items():
        cmd = subs.add_parser(name, help=desc)
        if name == "install-skills":
            cmd.add_argument("directory", type=Path, help="Agent skills directory")
            cmd.add_argument(
                "--dry-run", action="store_true", help="Preview changes without writing"
            )
            cmd.add_argument(
                "--replace",
                action="store_true",
                help="Update only unmodified copies managed by RPGTranslate",
            )
        if name in ("configure", "models", "doctor", "translate", "ocr"):
            cmd.add_argument(
                "--profile", default=None if name == "configure" else "strata"
            )
        if name in ("detect", "inspect", "translate", "find", "ocr"):
            cmd.add_argument("path", type=Path)
        if name in (
            "status",
            "report",
            "validate",
            "resume",
            "repair",
            "export",
            "cancel",
        ):
            cmd.add_argument("id")
        if name in ("inspect", "translate"):
            cmd.add_argument("--encoding")
        if name == "report":
            cmd.add_argument(
                "--include-source",
                action="store_true",
                help="Show private source excerpts for failed rows",
            )
        if name == "configure":
            cmd.add_argument("--adapter", choices=["api", "codex"])
            cmd.add_argument(
                "--adaptive",
                action=argparse.BooleanOptionalAction,
                default=None,
                help="Adapt parallel requests up to the configured concurrency limit",
            )
            cmd.add_argument(
                "--auto-tokens",
                action=argparse.BooleanOptionalAction,
                default=None,
                help="Grow completion space for batches and truncation, within context and job budget",
            )
            for field in (
                "url",
                "model",
                "key_env",
                "strata_profile",
                "context",
                "concurrency",
                "timeout",
                "temperature",
                "max_tokens",
                "retries",
                "backoff",
                "batch",
                "width",
                "input_price",
                "output_price",
                "token_budget",
            ):
                cls = (
                    float
                    if field
                    in (
                        "input_price",
                        "output_price",
                        "backoff",
                        "temperature",
                        "timeout",
                    )
                    else type(getattr(provider.Profile(), field))
                )
                cmd.add_argument("--" + field.replace("_", "-"), type=cls)
            cmd.add_argument(
                "--disable-thinking",
                action=argparse.BooleanOptionalAction,
                dest="thinking",
                default=None,
            )
        if name in ("translate", "ocr"):
            cmd.add_argument("--target", default="en")
            cmd.add_argument("--source")
            cmd.add_argument("--style", default="natural, faithful")
            cmd.add_argument("--output", type=Path)
        if name in ("translate", "resume", "repair"):
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--background", action="store_true")
            mode.add_argument(
                "--wait",
                action="store_true",
                help="Wait for the final result (default)",
            )
            cmd.add_argument(
                "--max-passes",
                type=int,
                choices=range(1, 21),
                metavar="1..20",
                default=2 if name == "translate" else 1,
                help="Maximum passes including the first (translate defaults to 2, resume and repair to 1)",
            )
            cmd.add_argument(
                "--stall-exit",
                type=int,
                choices=range(1, 21),
                metavar="1..20",
                default=2,
                help="Stop after this many passes without progress",
            )
            cmd.add_argument(
                "--concurrency",
                type=int,
                choices=range(1, 33),
                metavar="1..32",
                help="Override profile concurrency for this run only",
            )
        if name in ("translate", "resume", "repair", "export"):
            cmd.add_argument(
                "--on-unresolved",
                choices=["fail", "keep-source"],
                default="fail",
                help="Block export (default) or publish a partial copy with original unresolved text",
            )
        if name == "translate":
            cmd.add_argument(
                "--strict-width",
                action="store_true",
                help="Treat MV and MZ event dialogue overflow as an error",
            )
            cmd.add_argument(
                "--fresh", action="store_true", help="Ignore shared translation memory"
            )
        if name == "ocr":
            cmd.add_argument("--ocr-lang", default="eng")
    return p


def dispatch(a):
    cmd = a.action
    if cmd == "configure":
        if a.adapter == "codex" and not a.profile:
            raise provider.Fault("Choose a named Codex connection with --profile NAME.")
        return provider.configure(
            a.profile or "strata",
            {
                k: v
                for k, v in vars(a).items()
                if k not in ("action", "profile", "json") and v is not None
            },
        )
    if cmd == "install-skills":
        from .agent_install import install

        return install(a.directory, replace=a.replace, dry_run=a.dry_run)
    if cmd == "profiles":
        return dict(profiles=sorted(provider.profiles()))
    if cmd == "models":
        # Keep the CLI's boolean field. Only an affirmative report means loaded.
        models = provider.load(a.profile).models()
        return dict(models=[dict(m, loaded=m["loaded"] is True) for m in models])
    if cmd == "doctor":
        profile = provider.load(a.profile)
        discovery = profile.check_model()
        return dict(
            profile=a.profile,
            model=profile.model,
            context=profile.context,
            python=sys.version.split()[0],
            node=shutil.which("node"),
            ocr=shutil.which("tesseract"),
            state=str(provider.home()),
            discovery=discovery,
            inference_tested=False,
        )
    if cmd == "find":
        found = []
        root = a.path.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("Select a directory")
        errors = []
        for base, dirs, names in os.walk(
            root, onerror=lambda e: errors.append("unreadable directory")
        ):
            dirs[:] = [
                d
                for d in dirs
                if not d.startswith(".") and not (Path(base) / d).is_symlink()
            ]
            try:
                folder = Path(base)
                if any(x.is_symlink() for x in folder.iterdir()):
                    errors.append("Directory containing links excluded")
                    continue
                engine = games.identify(folder)
                packed = [folder / n for n in names if n.lower().endswith(".rgss2a")]
                if packed:
                    if engine or len(packed) > 1 or not packed[0].is_file():
                        errors.append("Ambiguous VX archive folder")
                        continue
                    with packed[0].open("rb") as stream:
                        if stream.read(8) == b"RGSSAD\0\x01":
                            engine = "vx"
                        else:
                            errors.append("Unsupported VX archive header")
                if engine:
                    found.append(
                        dict(
                            path=str(
                                folder.parent
                                if folder != root
                                and folder.name.lower() == "www"
                                and (folder.parent / "Game.exe").is_file()
                                else folder
                            ),
                            engine=engine,
                        )
                    )
                    dirs.clear()
                for name in names:
                    if name.lower().endswith((".zip", ".nw")):
                        found.append(
                            dict(path=str(folder / name), engine="inspect archive")
                        )
            except (ValueError, OSError):
                errors.append("Unreadable game metadata")
        return dict(games=found, warnings=errors)
    if cmd in ("detect", "inspect"):
        with games.source(a.path.resolve(strict=True)) as root:
            result, docs = games.scan(
                root, getattr(a, "encoding", None), cmd == "inspect"
            )
            result["archive"] = a.path.is_file()
            if docs:
                result["categories"] = dict(
                    Counter(u.kind for d in docs.values() for u in d.units)
                )
                result["source"] = text.detect(games.language_sample(docs))
            return result
    if cmd == "jobs":
        return dict(
            jobs=[
                jobs.summary(jobs.read(p))
                for p in sorted(provider.home().glob("*/job.json"))
            ]
        )
    if cmd == "report":
        return jobs.report(a.id, a.include_source)
    if cmd == "status":
        return jobs.summary(jobs.get(a.id))
    if cmd == "validate":
        return jobs.validate(a.id)
    if cmd == "cancel":
        return jobs.cancel(a.id)
    if cmd == "ocr":
        from .ocr import translate_image

        return translate_image(a)
    initial = cmd == "translate"
    jid = (
        jobs.create(
            a.path,
            a.output,
            a.profile,
            target=a.target,
            source=a.source,
            style=a.style,
            fresh=a.fresh,
            encoding=a.encoding,
            strict_width=a.strict_width,
        )
        if initial
        else a.id
    )
    jobs.get(jid)
    if cmd == "export":
        return jobs.Job(jid).run(offline=True, on_unresolved=a.on_unresolved)
    if a.background:
        finished = jobs.queue(jid)
        if finished:
            return finished
        flags = [
            "--max-passes",
            str(a.max_passes),
            "--stall-exit",
            str(a.stall_exit),
            "--on-unresolved",
            a.on_unresolved,
        ]
        if a.concurrency:
            flags.extend(["--concurrency", str(a.concurrency)])
        try:
            subprocess.Popen(
                [sys.executable, "-I", "-m", "rpgtranslate", "_run", jid, *flags],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                cwd=provider.home(),
                env={**os.environ, "RPGTRANSLATE_HOME": str(provider.home())},
            )
        except OSError:
            jobs.cancel(jid)
            raise provider.Fault(f"Could not start worker. Resume job {jid}") from None
        return dict(id=jid, status="submitted")
    return run_job(jid, initial, a)


def run_job(jid, initial, a):
    return jobs.Job(jid).run(
        initial,
        max_passes=a.max_passes,
        stall_exit=a.stall_exit,
        on_unresolved=a.on_unresolved,
        repair=a.action == "repair",
        concurrency=a.concurrency,
    )


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) >= 2 and argv[0] == "_run":
        worker = parser().parse_args(["resume", *argv[1:]])
        run_job(worker.id, True, worker)
        return 0
    machine = "--json" in argv
    if machine:
        argv.remove("--json")
    try:
        args = parser().parse_args(argv)
        result = dispatch(args)
        code = {"failed": 3, "cancelled": 4, "partial": 5}.get(result.get("status"), 0)
    except Exception as e:
        result = dict(error=jobs.describe(e))
        code = 2
    if machine:
        print(json.dumps(result, ensure_ascii=True))
    else:
        for key, value in result.items():
            if value is not None:
                printed = (
                    json.dumps(value, ensure_ascii=False, indent=2)
                    if isinstance(value, (list, dict))
                    else str(value)
                )
                print(
                    f"{key.replace('_', ' ').capitalize():20} {''.join(c if c.isprintable() or c == chr(10) else '?' for c in printed)}"
                )
    return code

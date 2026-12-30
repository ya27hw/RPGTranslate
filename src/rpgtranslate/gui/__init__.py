"""Optional native desktop entry point. The CLI does not depend on Qt."""


def main():
    import argparse

    from .. import provider, recovery

    parser = argparse.ArgumentParser(prog="rpgtranslate-gui")
    parser.add_argument(
        "--recover",
        action="store_true",
        help="Resume eligible interrupted translations at login",
    )
    recover = parser.parse_args().recover
    if recover and not recovery.pending():
        return 0
    try:
        from . import background
        from .window import Window, application
    except ModuleNotFoundError as exc:
        if exc.name != "PySide6":
            raise
        parser.exit(
            1,
            "Install RPGTranslate with the desktop extra. See the README for setup.\n",
        )
    try:
        return background.run(application(), Window, recover)
    except (OSError, provider.Fault) as exc:
        background.notify(
            "RPGTranslate could not start",
            "Check the running editor and local settings.",
        )
        parser.exit(1, str(exc) + "\n")

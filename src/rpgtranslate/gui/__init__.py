"""Optional native desktop entry point. The CLI does not depend on Qt."""


def main():
    import sys

    try:
        from .window import Window, application
    except ModuleNotFoundError as exc:
        if exc.name != "PySide6":
            raise
        sys.exit(
            "Install RPGTranslate with the desktop extra. See the README for setup."
        )
    app = application()
    window = Window()
    window.show()
    return app.exec()

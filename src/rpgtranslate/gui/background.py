"""One Linux desktop owner per private state folder. No game text crosses IPC."""

import os
import stat
import sys
import time
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QProcess, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from .. import jobs, provider


def install_autostart(launcher):
    """Install the login check beside other user entries, never as a system service."""
    launcher = Path(launcher)
    if not launcher.is_absolute() or any(c in str(launcher) for c in '\\"$`%\r\n'):
        raise ValueError("Unsupported desktop launcher path")
    config = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    if not config.is_absolute():
        config = Path.home() / ".config"
    path = config / "autostart" / "rpgtranslate-recovery.desktop"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError("Existing recovery entry is a symlink. Keeping it.")
    if path.exists():
        fields = path.read_text(encoding="utf-8").splitlines()
        if "X-RPGTranslate-Managed=true" not in fields:
            raise ValueError("Existing recovery entry is unmanaged. Keeping it.")
        if any(
            line.lower() in ("hidden=true", "x-gnome-autostart-enabled=false")
            for line in fields
        ):
            return path  # Respect an explicit opt-out through desktop settings.
    provider.atomic(
        path,
        f"""[Desktop Entry]
Type=Application
Name=RPGTranslate recovery
Comment=Continue unfinished translation jobs at sign-in
Exec="{launcher}" --recover
Terminal=false
NoDisplay=true
X-RPGTranslate-Managed=true
""".encode(),
    )
    return path


def notify(title, detail):
    """Desktop messages stay generic even on a locked screen."""
    if os.environ.get("QT_QPA_PLATFORM") in ("offscreen", "minimal"):
        return
    if sys.platform.startswith("linux"):
        QProcess.startDetached(
            "notify-send", ["--app-name=RPGTranslate", "--", title, detail]
        )


def endpoint(home):
    # Unix domain socket paths have a short platform limit. Even if the draft
    # folder has a long path, the socket must remain inside a private directory.
    path = home / "editor.sock"
    if len(os.fsencode(path)) < 100:
        return str(path)
    uid = os.getuid()
    suffix = sha256(os.fsencode(home)).hexdigest()[:24]
    folder = Path("/tmp") / f"rpgtranslate-{uid}-{suffix}"
    folder.mkdir(mode=0o700, exist_ok=True)
    details = folder.lstat()
    if (
        not stat.S_ISDIR(details.st_mode)
        or details.st_uid != uid
        or details.st_mode & 0o077
    ):
        raise provider.Fault("The editor socket directory is not private.")
    return str(folder / "editor.sock")


def forward(name, command):
    """The first process may have taken its lock but not yet begun listening."""
    deadline = time.monotonic() + 4
    while time.monotonic() < deadline:
        sock = QLocalSocket()
        sock.connectToServer(name)
        if sock.waitForConnected(150):
            sock.write(command)
            sock.flush()
            if sock.bytesAvailable() or sock.waitForReadyRead(3000):
                return bytes(sock.read(1)) == b"K"
            return False
        time.sleep(0.04)
    return False


def listen(name, window):
    path = Path(name)
    if path.exists() or path.is_symlink():
        if not stat.S_ISSOCK(path.lstat().st_mode):
            raise provider.Fault("The editor socket path is unavailable.")
        # The caller holds the exclusive owner lock, so this is a stale socket.
        path.unlink()
    server = QLocalServer(window)
    server.setSocketOptions(QLocalServer.UserAccessOption)

    def connect():
        while server.hasPendingConnections():
            sock = server.nextPendingConnection()

            def handle(sock=sock):
                if not sock.bytesAvailable():
                    return
                action = {b"S": window.show_editor, b"R": window.recover_pending}.get(
                    bytes(sock.read(1))
                )
                if action:
                    sock.write(b"K")
                    sock.flush()
                    action()
                sock.disconnectFromServer()

            sock.readyRead.connect(handle)
            sock.disconnected.connect(sock.deleteLater)
            QTimer.singleShot(5000, sock, sock.abort)
            handle()

    server.newConnection.connect(connect)
    if not server.listen(name):
        raise provider.Fault("Could not start the private editor connection.")
    return server


def run(app, create_window, recover):
    """A second launcher reopens the live editor rather than taking its draft."""
    with ExitStack() as stack:
        if sys.platform.startswith("linux"):
            home = provider.home()
            name = endpoint(home)
            try:
                stack.enter_context(jobs.exclusive(home / "editor.lock"))
            except provider.Fault:
                if forward(name, b"R" if recover else b"S"):
                    return 0
                raise provider.Fault("The running editor did not respond.")
        window = create_window()
        if sys.platform.startswith("linux"):
            server = listen(name, window)
            stack.callback(server.close)
        app.setQuitOnLastWindowClosed(False)
        window.closed.connect(app.quit)
        if recover:
            window.background = True
            QTimer.singleShot(0, window.recover_pending)
        else:
            window.show()
        return app.exec()

# RPGTranslate

Translate RPG Maker text in a desktop editor. Open a folder, edit lines side by side, and export a new copy. **You can do all three offline, without an account or a model.**

![RPGTranslate editor showing invented interface labels translated from English into French](docs/editor.png)

## Install on Linux

You need **Python 3.11 or newer** with `venv` and `pip`, or `uv`. The installer downloads the app’s dependencies and adds a menu shortcut for your user account.

1. Select **Code → Download ZIP** on GitHub and extract the ZIP.
2. Open a terminal in the extracted folder and run the command below.
3. Open **RPGTranslate** from your applications menu.

```sh
sh install-desktop.sh
```

If the menu has not refreshed, run `~/.local/bin/rpgtranslate-gui`. To update, run the installer again from a newer download. Existing drafts stay in their own directory.

<details>
<summary>Run from a virtual environment instead</summary>

From the extracted folder, run these commands on Linux.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install '.[desktop]'
rpgtranslate-gui
```

This also installs the command-line tool. Run `rpgtranslate --help` for batch translation, job recovery, validation and OCR options. For the CLI alone, install with `python -m pip install .` in a virtual environment.

</details>

## Your first translation

1. **Choose the language** under **Translate into**. Leave the original on automatic detection or select it yourself.
2. **Open a folder** or drop a folder, ZIP or plain `.nw` archive onto the start screen. Choose the whole project so the exported copy includes its other files.
3. **Select a line** and type in the Translation box. Press **Ctrl+Enter** to save and move on. **Copy original** helps you preserve codes like `%1` and line breaks.
4. **Review** the Missing and Review filters. Check **Scan notes** for content the editor skipped.
5. **Export copy** and choose a new folder name. If any translations are missing, you can keep the originals or return to editing.

**To resume**, open the same unchanged project at the same path with the same language pair. Press **Ctrl+S** to save a line without moving. Use **Ctrl+F** to search both columns.

## Optional automatic translation

Choose **Set up provider**, give the connection a name, and enter the API base URL of an OpenAI-compatible server you trust. For example, a local server might use `http://127.0.0.1:8080/v1`. No server is bundled.

- If the server needs a key, set it in an environment variable before starting the app. Enter only the **variable name** in the editor.
- Choose **Find models** to request a list, or type a model ID. Select **Use provider**.
- Select **Fill missing**. Check the destination before confirming. This fills missing lines across all files, including filtered-out lines. Use **Stop after batch** to pause and **Fill missing** to continue.

The provider receives text, surrounding lines, speaker examples and relevant glossary entries. It may store data or charge for requests. A local proxy can also forward requests. Use the manual workflow to keep text entirely on your device.

## What works

| Input | Coverage |
| --- | --- |
| RPG Maker MV and MZ | Recognized database and event text, plus selected plugin fields and literal strings |
| XP, VX and VX Ace | Recognized records and events in accessible data files |
| 2000 and 2003 | Standard LCF data. Install Node.js 18 or newer for these formats |
| WOLF RPG Editor | Experimental support for some unencrypted data |
| Images | Optional CLI OCR with Tesseract and language data. Writes a separate text file |

Use projects you have permission to edit. Encrypted packages require authorized, unpacked data. RPGTranslate reads data without launching the project. It checks file integrity and reopens edited formats before publishing the copy. **Test the result yourself** for missing text, line fit, fonts and behavior. The copy can still contain executable files from the input.

## Privacy and help

Drafts, profiles and job history live in `~/.local/share/rpgtranslate-desktop` by default. They can contain source text and paths and are not encrypted. Keep that directory outside your projects. Set `RPGTRANSLATE_HOME` to use a different private directory. For bug reports, reproduce the issue with invented text and remove identifying details.

- **Missing `libEGL.so.1` on Ubuntu or Debian?** Install `libegl1` with your system package manager, then run the installer again.
- **Nothing detected?** Check that the folder includes the project data. Use a single project per folder or archive.
- **A line won’t save?** Copy its original text, then replace the words while preserving control codes, line breaks and placeholders.
- **Can’t connect?** Check the API base URL, loaded model and environment variable. You can keep editing by hand.

See the [desktop guide](docs/desktop.md) for more detail. The screenshots use synthetic labels.

<details>
<summary>Development and third-party notices</summary>

Install the desktop extra as shown above and Node.js 18 or newer. Run `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests` in the virtual environment. Tests use generated data and temporary loopback servers.

The [legacy codec](src/rpgtranslate/lcf/README.md) includes [rpgrt and liblcf notices](src/rpgtranslate/lcf/NOTICE.txt). The WOLF adapter includes a [third-party MIT license](src/rpgtranslate/WOLF-LICENSE.txt).

</details>

# Building the LCF codec

The checked-in CommonJS bundle requires Node.js 18 or newer. Runtime installation does not require npm or a network connection. The bridge only receives file bytes over pipes. It never opens the game or imports its files.

Rebuild from this directory in a disposable checkout or a temporary directory containing `bridge.mjs`, `package.json`, and `package-lock.json`. Node.js 24.22.1 and npm 11.19.1 were used for the reference build.

```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
cp node_modules/rpgrt/LICENSE NOTICE.txt
node -p "Object.keys(require('./build/meta.json').inputs)"
```

Compare the regenerated `codec.cjs` and `NOTICE.txt` byte for byte to the distributed files. Only the bridge and [rpgrt 0.3.1](https://github.com/johannschopplich/rpgrt) enter the bundle. The rpgrt license includes attribution for the generated [liblcf](https://github.com/EasyRPG/liblcf) tables. esbuild is a build dependency. Python handles code pages, so the optional rpgrt encoding module and its dependencies are excluded.

From the project root, run `PYTHONPATH=src python3 -m unittest discover -s tests -p test_legacy.py`. Run `PYTHONPATH=src python3 tests/test_legacy.py /path/to/TestGame` against a separate [EasyRPG TestGame](https://github.com/EasyRPG/TestGame) checkout to test every LCF file in the 2000 and 2003 suites. The latter prefixes all editable strings in temporary files to stress length updates, then reverses the edits and compares bytes. It never launches or distributes the samples.

## Editing limits

The adapter edits standard LDB text, common and battle events, LMT map names and LMU dialogue, choices and hero names. Message rows keep their original command positions. The caller must keep actor names consistent with event predicates. Only standard LCF headers are accepted. Saves, executable code, image text, editor labels, custom commands and unknown extension chunks stay outside the translated set. A file with noncanonical serialization is preserved with a warning if it decodes but cannot be re-encoded exactly. Invalid structures fail closed.

Each input and output is limited to 32 MiB. Each codec request has a 30-second deadline and runs under a 384 MiB Node old-space limit. Automatic encoding checks try UTF-8, Japanese Windows CP932 and Western CP1252 per file. EasyRPG INI hints and explicit code-page settings take precedence. Short or mixed samples can be ambiguous. Verify detected language and encoding before a full translation.

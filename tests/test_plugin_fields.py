"""Static plugin field extraction with generated MV data only."""

import json
import os
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from rpgtranslate import editor, modern, provider


def plugin(name, **params):
    return {"name": name, "parameters": params, "status": True}


def command(code, *args):
    return {"code": code, "parameters": list(args)}


class PluginFieldsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.settings = self.root / "plugins.js"
        self.events = self.root / "CommonEvents.json"

    def plugins(self, *records):
        self.settings.write_bytes(
            b"// wrapper\r\nvar $plugins = " + json.dumps(records).encode() + b";\r\n"
        )
        return modern.active_plugins(self.settings)

    def events_doc(self, plugins, *commands):
        data = [None, {"list": list(commands)}]
        self.events.write_text(json.dumps(data), encoding="utf8")
        return modern.parse(self.events, "mv", plugins=plugins)

    def test_option_names_and_commands_preserve_exact_lookup_after_roundtrip(self):
        original = {
            "Name": "環境音",
            "SwitchID": "31",
            "Script": "play()",
            "HiddenFlag": "true",
        }
        for group in ("SwitchOptions", "数値項目", "VolumeOptions", "文字項目"):
            with self.subTest(group=group):
                enabled = self.plugins(
                    plugin(
                        "CustomizeConfigItem",
                        **{group: json.dumps([json.dumps(original)])},
                    )
                )
                settings = modern.parse(self.settings, "mv")
                self.assertEqual(settings.render({}), self.settings.read_bytes())
                doc = self.events_doc(
                    enabled,
                    command(356, "cc_unlock 環境音"),
                    command(356, "オプション任意項目の隠し解除 環境音  extra"),
                    command(356, "CC_UNLOCK Unknown"),
                    command(356, r"CC_UNLOCK \v[2]"),
                    command(401, "確認"),
                )
                self.assertEqual(
                    [u.kind for u in doc.units],
                    ["dialogue", "config_option", "config_option"],
                )
                self.assertTrue(
                    all(u.context.startswith("plugin field ") for u in doc.units[1:])
                )
                self.assertEqual([u.text for u in settings.units], ["環境音"])
                self.assertEqual(settings.units[0].kind, "config_option")
                self.assertEqual(len(doc.warnings), 2)
                value = 'Ambient "Sound"'
                raw = settings.render({settings.units[0].key: value})
                self.settings.write_bytes(raw)
                self.assertTrue(raw.startswith(b"// wrapper\r\nvar $plugins = "))
                self.assertTrue(raw.endswith(b";\r\n"))
                params = json.loads(raw.split(b" = ", 1)[1][:-3])[0]["parameters"]
                option = json.loads(json.loads(params[group])[0])
                expected = value.replace(" ", "\u00a0")
                self.assertEqual(option, original | {"Name": expected})
                self.events.write_bytes(
                    doc.render({u.key: value for u in doc.units[1:]})
                )
                lines = [
                    c["parameters"][0]
                    for c in json.loads(self.events.read_bytes())[1]["list"]
                ]
                self.assertEqual(lines[0].split(" ")[1], option["Name"])
                self.assertEqual(
                    lines[1], f"オプション任意項目の隠し解除 {expected}  extra"
                )
                self.assertEqual(
                    lines[2:], ["CC_UNLOCK Unknown", r"CC_UNLOCK \v[2]", "確認"]
                )
                again = modern.active_plugins(self.settings)
                loaded = modern.parse(self.events, "mv", plugins=again)
                self.assertEqual([u.text for u in loaded.units], ["確認", value, value])
                self.assertEqual(modern.parse(self.settings, "mv").units[0].text, value)
                self.assertEqual(loaded.render({}), self.events.read_bytes())

    def test_shop_caption_consumes_one_word_and_leaves_dispatch_intact(self):
        enabled = self.plugins(
            plugin("TMGreedShop", greedCommand="購入", showSellCommand="true")
        )
        settings = modern.parse(self.settings, "mv")
        self.assertEqual([u.text for u in settings.units], ["購入"])
        doc = self.events_doc(
            enabled,
            command(356, "greedShop"),
            command(356, "greedCommand 作成"),
            command(356, r"greedCommand \V[1]"),
            command(356, "greedcommand WrongCase"),
            command(356, "greedCommand img/test.png"),
        )
        self.assertEqual([u.text for u in doc.units], ["作成"])
        key = doc.units[0].key
        raw = doc.render({key: "Make Item"})
        self.assertEqual(
            json.loads(raw)[1]["list"][1], command(356, "greedCommand Make\u00a0Item")
        )
        self.events.write_bytes(raw)
        self.assertEqual(
            modern.parse(self.events, "mv", plugins=enabled).units[0].text, "Make Item"
        )
        for unsafe in ("a\nb", "a\tb", " first"):
            with self.assertRaises(ValueError):
                doc.render({key: unsafe})

    def test_only_allowlisted_input_captions_are_added(self):
        enabled = self.plugins(
            plugin(
                "Mano_InputConfig",
                textApply="適用",
                textCancel="戻る",
                textSymbol7="操作",
                commandName="標準",
                textUp="↑",
                textDefault="img/logo.png",
                textOK="hint.png",
                textSymbol1="private",
                textHandler="run()",
                button4='{"symbol":"ok"}',
            ),
            plugin("Other", textApply="ignore"),
            plugin("TMGreedShop", greedCommand="disabled") | {"status": False},
        )
        self.assertNotIn("tmgreedshop", enabled)
        doc = modern.parse(self.settings, "mv")
        self.assertEqual([u.text for u in doc.units], ["標準", "適用", "戻る", "操作"])
        self.assertEqual(
            self.events_doc(enabled, command(356, "greedCommand Craft")).units, []
        )
        self.assertTrue(all(u.kind == "menu" for u in doc.units))

    def test_malformed_or_disabled_settings_do_not_activate_commands(self):
        enabled = self.plugins(
            plugin("CustomizeConfigItem", NumberOptions='["broken"]'),
            plugin("Mano_InputConfig", textApply="x") | {"status": False},
        )
        doc = modern.parse(self.settings, "mv")
        self.assertFalse(doc.units)
        self.assertTrue(any("invalid option list" in w for w in doc.warnings))
        self.assertEqual(
            self.events_doc(enabled, command(356, "CC_UNLOCK Foo")).units, []
        )
        self.settings.write_text("var $plugins = []; run();", encoding="utf8")
        with self.assertRaises(ValueError):
            modern.active_plugins(self.settings)

    def test_actor_metadata_does_not_include_nicknames_or_bad_ids(self):
        path = self.root / "Actors.json"
        path.write_text(
            json.dumps([None, {"id": 7, "name": "A", "nickname": "B"}, {"name": "C"}])
        )
        doc = modern.parse(path, "mv")
        self.assertEqual([u.actor_id for u in doc.units], [7, 0, 2])
        doc = self.events_doc(
            {},
            command(303, 7, 12),
            command(303, True, 8),
            command(303, 0, 8),
            command(303, 4, -1),
            command(320, 7, "A"),
            command(324, 7, "B"),
            command(111, 4, 7, 1, "C"),
            command(320, False, "D"),
        )
        self.assertEqual(doc.name_inputs, ((7, 12),))
        self.assertEqual([u.actor_id for u in doc.units], [7, 0, 7, 0])
        self.assertEqual(
            [u.compares_name for u in doc.units], [False, False, True, False]
        )

    def test_partial_edit_must_not_shadow_an_existing_command_key(self):
        options = [json.dumps({"Name": s}) for s in ("First", "My\u00a0option")]
        self.plugins(plugin("CustomizeConfigItem", SwitchOptions=json.dumps(options)))
        settings = modern.parse(self.settings, "mv")
        with self.assertRaisesRegex(ValueError, "ambiguous option"):
            settings.render({settings.units[0].key: "My option"})

    def test_draft_updates_linked_labels_and_rejects_ambiguous_options(self):
        source = self.root / "source"
        data = source / "data"
        data.mkdir(parents=True)
        (source / "js").mkdir()
        (data / "System.json").write_text("{}", encoding="utf8")
        self.events = data / "CommonEvents.json"
        self.settings = source / "js" / "plugins.js"
        enabled = self.plugins(
            plugin(
                "CustomizeConfigItem",
                NumberOptions=json.dumps(
                    [json.dumps({"Name": value}) for value in ("速度", "音量")]
                ),
            ),
            plugin("TMGreedShop", greedCommand="作成"),
        )
        self.events_doc(
            enabled,
            command(356, "CC_UNLOCK 速度"),
            command(356, "greedCommand 作成"),
            command(356, "CC_UNLOCK Unused"),
        )
        dest = self.root / "export"
        with (
            patch.dict(os.environ, {"RPGTRANSLATE_HOME": str(self.root / "state")}),
            closing(editor.Project(source, "en", "ja")) as project,
        ):
            by_text = {r.unit.text: i for i, r in enumerate(project.rows)}
            self.assertEqual(len(project.rows), 3)
            self.assertEqual(len(project.rows[by_text["速度"]].places), 2)
            self.assertEqual(len(project.rows[by_text["作成"]].places), 2)
            project.edit(by_text["作成"], "Build gear")
            project.edit(by_text["速度"], "Game speed")
            project.edit(by_text["音量"], "Game speed")
            with self.assertRaises(provider.Fault):
                project.export(dest)
            self.assertFalse(dest.exists())
            # The previously unmatched command would start unlocking a real
            # option. Re-reading the staged data must catch this extra binding.
            project.edit(by_text["音量"], "Unused")
            with self.assertRaises(provider.Fault):
                project.export(dest)
            self.assertFalse(dest.exists())
            project.edit(by_text["音量"], "Sound level")
            self.assertEqual(project.export(dest)["patch"], "verified")
            self.assertEqual(project.verify(dest)["patch"], "verified")
        options = modern.active_plugins(dest / "js" / "plugins.js")[
            "customizeconfigitem"
        ]
        events = json.loads((dest / "data" / "CommonEvents.json").read_bytes())[1][
            "list"
        ]
        self.assertIn(events[0]["parameters"][0].split(" ")[1], options)
        self.assertEqual(
            events[1]["parameters"][0].split(" "), ["greedCommand", "Build\u00a0gear"]
        )

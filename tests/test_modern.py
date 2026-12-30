"""MV and MZ fixtures built without proprietary game data or runtime code."""

import codecs
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rpgtranslate.modern import parse


def command(code, *params, indent=0):
    return {"code": code, "indent": indent, "parameters": list(params)}


class ModernTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def load(self, name, data, engine="mz"):
        path = self.root / name
        raw = data if isinstance(data, bytes) else json.dumps(data).encode()
        path.write_bytes(raw)
        doc = parse(path, engine)
        self.assertEqual(doc.render({}), raw)
        self.assertEqual(len({u.key for u in doc.units}), len(doc.units))
        return doc

    def test_only_change_selected_json_string(self):
        raw = (
            codecs.BOM_UTF8
            + (
                '[null,\r\n {"id":9, "name":"薬","description":"HP+10",'
                '"price":1.2345600e+02,"note":"<id:薬>"}]\r\n'
            ).encode()
        )
        for engine in ("mv", "mz"):
            doc = self.load("Items.json", raw, engine)
            name, description = doc.units
            self.assertEqual((name.kind, name.text), ("item", "薬"))
            self.assertEqual(description.text, "HP+10")
            edited = doc.render({name.key: 'Potion "A"'})
            self.assertEqual(edited, raw.replace("薬".encode(), b'Potion \\"A\\"', 1))
            self.assertEqual((self.root / "Items.json").read_bytes(), raw)
            again = self.load("Items.json", edited, engine)
            self.assertEqual([u.key for u in doc.units], [u.key for u in again.units])
            self.assertEqual(again.units[0].text, 'Potion "A"')

    def test_database_fields_and_system_terms(self):
        for table, kind in {
            "Actors": "name",
            "Classes": "term",
            "Skills": "skill",
            "Items": "item",
            "Weapons": "item",
            "Armors": "item",
            "Enemies": "enemy",
            "States": "term",
        }.items():
            data = [
                None,
                {"name": "薬", "id": 2, "battlerName": "内", "note": "<keep>"},
            ]
            if table == "Actors":
                data[1].update(nickname="魔女", profile="雪")
            elif table in ("Skills", "States"):
                data[1].update(description="炎", message1="%1", message4=r"\C[0]%2")
            doc = self.load(table + ".json", data)
            self.assertEqual(doc.units[0].kind, kind)
            self.assertEqual(
                {u.text for u in doc.units}, set(data[1].values()) - {2, "内", "<keep>"}
            )
            edits = {u.key: "new " + u.text for u in doc.units}
            record = json.loads(doc.render(edits))[1]
            self.assertEqual(
                (record["id"], record["battlerName"], record["note"]),
                (2, "内", "<keep>"),
            )
            self.assertTrue(doc.warnings)

        system = {
            "terms": {"commands": [None, "攻撃"], "messages": {"hit": "%1"}},
            "gameTitle": "物語",
            "currencyUnit": "金",
            "elements": ["", "火"],
            "weaponTypes": ["槍"],
            "skillTypes": ["雷"],
            "armorTypes": ["盾"],
            "equipTypes": ["鎧"],
            "switches": ["internal"],
            "variables": ["id"],
            "locale": "ja_JP",
            "title1Name": "Asset",
        }
        doc = self.load("System.json", system)
        self.assertEqual(
            {u.text for u in doc.units},
            {"攻撃", "%1", "物語", "金", "火", "槍", "雷", "盾", "鎧"},
        )
        self.assertEqual([u.kind for u in doc.units if u.text == "攻撃"], ["menu"])
        self.assertEqual(
            json.loads(doc.render({doc.units[0].key: "A"}))["locale"], "ja_JP"
        )

    def test_map_speaker_and_nested_choice_pairs_are_contextual(self):
        commands = [
            command(101, "Actor1", 1, 0, 0, "桃"),
            command(401, r"一\N[1]"),
            command(401, "二"),
            command(102, ["はい", "いいえ"], 1),
            command(402, 0, "はい"),
            command(102, ["はい"], indent=1),
            command(402, 0, "はい", indent=1),
            command(404, indent=1),
            command(402, 1, "いいえ"),
            command(404),
            command(405, "昔"),
            command(320, 1, "新名"),
            command(324, 1, "あだ名"),
            command(325, 1, "プロフィール"),
            command(0),
        ]
        data = {
            "displayName": "村",
            "data": [0, 4, 3],
            "events": [None, {"name": "EV001", "pages": [{"list": commands}]}],
        }
        doc = self.load("Map001.json", data)
        self.assertEqual(
            [u.speaker for u in doc.units if u.kind == "dialogue"], ["桃", "桃", ""]
        )
        choices = [u for u in doc.units if u.kind == "choice"]
        self.assertEqual([u.text for u in choices], ["はい", "いいえ", "はい"])
        self.assertEqual(
            [u.text for u in doc.units if u.kind == "name"],
            ["村", "桃", "新名", "あだ名"],
        )
        edits = dict(zip([u.key for u in choices], ["Yes", "No", "Sure"]))
        edited = doc.render(edits)
        commands[3]["parameters"][0] = ["Yes", "No"]
        commands[4]["parameters"][1] = "Yes"
        commands[5]["parameters"][0] = ["Sure"]
        commands[6]["parameters"][1] = "Sure"
        commands[8]["parameters"][1] = "No"
        self.assertEqual(json.loads(edited), data)
        again = self.load("Map001.json", edited)
        self.assertEqual(
            {u.key: u.text for u in again.units if u.kind == "choice"}, edits
        )

    def test_common_events_and_troops_only_expose_command_text(self):
        page = {"list": [command(101, "Face", 0, 0, 2), command(401, "Welcome")]}
        for name, data in (
            ("Troops.json", [None, {"name": "Internal", "pages": [page]}]),
            ("CommonEvents.json", [None, {"name": "Internal", **page}]),
        ):
            doc = self.load(name, data, "mv")
            self.assertEqual([u.text for u in doc.units], ["Welcome"])
            self.assertEqual(
                json.loads(doc.render({doc.units[0].key: "ようこそ"})),
                json.loads(json.dumps(data).replace("Welcome", "ようこそ")),
            )

    def test_plugin_wrapper_and_nested_strings(self):
        prefix = b"// Generated\r\n/* Comment */ var $plugins =\r\n"
        fields = {
            "Title": json.dumps("冒険"),
            "FontSize": "30",
            "Image": "Asset",
            "QuestCommandName": "日誌",
            "Messages": json.dumps(
                [json.dumps({"text": "村", "id": 42, "script": "call()"})]
            ),
            "ChoiceCommands": '[{"label":"Go","symbol":"return"}]',
        }
        plugins = [
            {"name": "Menus", "parameters": fields, "status": True},
            {"name": "Old", "parameters": {"Text": "ignore"}, "status": False},
        ]
        raw = prefix + json.dumps(plugins).encode() + b";\r\n"
        doc = self.load("plugins.js", raw)
        self.assertEqual([u.text for u in doc.units], ["冒険", "日誌", "村", "Go"])
        self.assertTrue(doc.warnings)
        edits = {u.key: "New " + u.text for u in doc.units}
        edited = doc.render(edits)
        self.assertTrue(edited.startswith(prefix))
        self.assertTrue(edited.endswith(b";\r\n"))
        result = json.loads(edited[len(prefix) : -3])[0]["parameters"]
        self.assertEqual(json.loads(result["Title"]), "New 冒険")
        self.assertEqual(
            json.loads(json.loads(result["Messages"])[0]),
            {"text": "New 村", "id": 42, "script": "call()"},
        )
        self.assertEqual(json.loads(result["ChoiceCommands"])[0]["symbol"], "return")
        self.assertEqual(result["Image"], "Asset")
        again = self.load("plugins.js", edited)
        self.assertEqual({u.key: u.text for u in again.units}, edits)

    def test_plugin_command_and_quest_data(self):
        params = {
            "messageText": "Hi",
            "iconId": "5",
            "choices": '[{"label":"Go"}]',
            "scriptText": "call()",
            "backgroundImage": "Night",
        }
        data = [
            {
                "list": [
                    command(357, "Pop", "open", "internal", params),
                    command(356, "unknown plugin args"),
                ]
            }
        ]
        doc = self.load("CommonEvents.json", data)
        self.assertEqual([u.text for u in doc.units], ["Hi", "Go"])
        self.assertTrue(doc.warnings)
        self.assertEqual(
            json.loads(doc.render({doc.units[0].key: "Bye"}))[0]["list"][0][
                "parameters"
            ][:3],
            ["Pop", "open", "internal"],
        )
        quests = {
            "quests": [
                {
                    "id": 1,
                    "name": "Road",
                    "description": "Find it",
                    "objectives": ["Find him", "Win"],
                    "variableId": "3",
                }
            ]
        }
        doc = self.load("Quests.json", quests)
        self.assertEqual(
            [u.text for u in doc.units], ["Road", "Find it", "Find him", "Win"]
        )
        self.assertEqual({u.kind for u in doc.units}, {"quest"})

    def test_more_display_literals(self):
        commands = [
            command(355, '$gameMessage.addText("One");'),
            command(355, "window.confirm('Two')"),
            command(355, "confirm(variable)"),
            command(
                357,
                "Demo",
                "show",
                "",
                {
                    "Tooltip": "Hint",
                    "Button Label": "Go",
                    "Subtitle": "Line",
                    "ScriptTooltip": "call()",
                },
            ),
        ]
        doc = self.load("CommonEvents.json", [{"list": commands}])
        self.assertEqual(
            [u.text for u in doc.units], ["One", "Two", "Hint", "Go", "Line"]
        )
        raw = doc.render({u.key: "I'm here" for u in doc.units})
        again = self.load("CommonEvents.json", raw)
        self.assertEqual([u.text for u in again.units], ["I'm here"] * 5)
        self.assertIn(b"confirm(variable)", raw)
        self.assertIn(b"call()", raw)

    def test_safe_script_replacement_stays_inside_literal(self):
        commands = [
            command(355, r"""  $gameMessage.add('She\'s "here"'); """),
            command(355, r'$gameMessage.setSpeakerName("Jo");'),
            command(355, r'window.alert( "Hi\nthere" )'),
        ]
        doc = self.load("CommonEvents.json", [{"list": commands}])
        self.assertEqual(
            [u.text for u in doc.units], ['She\'s "here"', "Jo", "Hi\nthere"]
        )
        payload = """'); fn("a"); //\n\\\u2028"""
        edits = {u.key: payload for u in doc.units}
        edited = doc.render(edits)
        calls = [c["parameters"][0] for c in json.loads(edited)[0]["list"]]
        self.assertEqual(calls[0].count("'"), 2)
        self.assertTrue(calls[0].startswith("  $gameMessage.add('"))
        self.assertTrue(calls[0].endswith("'); "))
        self.assertTrue(calls[2].endswith('" )'))
        self.assertFalse(any("\n" in call or "\u2028" in call for call in calls))
        again = self.load("CommonEvents.json", edited)
        self.assertEqual({u.key: u.text for u in again.units}, edits)

    def test_scripts_and_unrecognized_data_are_inert_and_reported(self):
        scripts = [
            "$gameMessage.add(x)",
            '$gameMessage.add("A" + x)',
            '$gameMessage.add("A"); evil()',
            'evil(); alert("B")',
            r"alert('\x61')",
            "alert('start')",
        ]
        commands = [command(355, s) for s in scripts] + [command(655, "evil()")]
        doc = self.load("CommonEvents.json", [{"list": commands}])
        self.assertEqual(doc.units, [])
        self.assertGreaterEqual(len(doc.warnings), len(scripts))
        unknown = self.load("Unrecognized.json", {"text": "abc"})
        self.assertFalse(unknown.units)
        self.assertTrue(unknown.warnings)

    def test_reject_malformed_or_ambiguous_data(self):
        for name, raw in [
            ("System.json", b'{"gameTitle":"A","gameTitle":"B"}'),
            ("System.json", b'{"value":NaN}'),
            ("System.json", b'{"value":1e500}'),
            ("System.json", b'{"gameTitle":"\\ud800"}'),
            ("System.json", b'{"gameTitle":"\xff"}'),
            ("System.json", b'{"gameTitle":false}'),
            ("System.json", b"{} extra"),
            ("System.json", b"[" * 2000 + b"]" * 2000),
            ("Items.json", {"name": "Wrong root"}),
            ("Map001.json", {"events": [None, {"pages": [{"list": {}}]}]}),
            ("CommonEvents.json", [{"list": [command(401)]}]),
            ("CommonEvents.json", [{"list": [command(402, 1, "bad")]}]),
            (
                "CommonEvents.json",
                [{"list": [command(102, ["yes"]), command(402, 0, "no")]}],
            ),
            ("plugins.js", b"var $plugins = []; doSomething();"),
            ("plugins.js", b"const $plugins = getPlugins();"),
            ("plugins.js", b"doSomething(); var $plugins = [];"),
        ]:
            with (
                self.subTest(name=name, data=str(raw)[:45]),
                self.assertRaises(ValueError),
            ):
                self.load(name, raw)

    def test_reject_invalid_edits_and_render_independently(self):
        doc = self.load("Items.json", [None, {"name": "Item"}])
        key = doc.units[0].key
        for invalid in ("", "   ", None, "\0", "\udfff"):
            with self.assertRaises(ValueError):
                doc.render({key: invalid})
        with self.assertRaises(ValueError):
            doc.render({"unrecognized": "text"})
        self.assertEqual(json.loads(doc.render({key: "A"}))[1]["name"], "A")
        self.assertEqual(json.loads(doc.render({key: "B"}))[1]["name"], "B")
        self.assertEqual(json.loads(doc.render({}))[1]["name"], "Item")

    def test_mv_draw_text_command_keeps_size_and_prefix(self):
        page = {
            "list": [
                command(356, "D_TEXT  宝箱 24"),
                command(356, "D_TEXT_SETTING ALIGN 3"),
            ]
        }
        doc = self.load("CommonEvents.json", [page], "mv")
        self.assertEqual([u.text for u in doc.units], ["宝箱"])
        self.assertTrue(doc.warnings)
        key = doc.units[0].key
        edited = doc.render({key: "Treasure chest"})
        commands = json.loads(edited)[0]["list"]
        self.assertEqual(commands[0]["parameters"], ["D_TEXT  Treasure chest 24"])
        self.assertEqual(commands[1], page["list"][1])
        again = self.load("CommonEvents.json", edited, "mv")
        self.assertEqual(again.units[0].text, "Treasure chest")
        with self.assertRaises(ValueError):
            doc.render({key: "Text\nCommand"})

    def test_escaped_keys_and_unsupported_plugin_settings(self):
        fields = {
            "Quest/Key": "Unknown",
            "QuestName": "Forest",
            "Script": {"text": "source()"},
            "context": "internal",
            "Choices": "[malformed",
            "Text": "https://example.org/",
        }
        plugins = [{"parameters": fields}]
        doc = self.load("plugins.js", b"var $plugins = " + json.dumps(plugins).encode())
        self.assertEqual([u.text for u in doc.units], ["Forest"])
        self.assertTrue(any("Quest~1Key" in warning for warning in doc.warnings))
        self.assertTrue(
            any("invalid nested JSON" in warning for warning in doc.warnings)
        )

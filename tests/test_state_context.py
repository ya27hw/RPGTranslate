"""Only provide state mechanics as supporting data for battle messages."""

import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from rpgtranslate import modern, pipeline


class StateContext(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def parse(self, *records, engine="mv", table="States"):
        path = self.root / (table + ".json")
        path.write_text(json.dumps([None, *records]), encoding="utf-8")
        return modern.parse(path, engine)

    def test_message_roles_and_effects_for_both_engines(self):
        state = dict(
            name="霧",
            message1="a",
            message2="b",
            message3="c",
            message4="d",
            traits=[
                dict(code=21, dataId=6, value=0.8),
                dict(code=21, dataId=5, value=1.25),
                dict(code=21, dataId=2, value=0.9),
                dict(code=21, dataId=4, value=1),
                dict(code=22, dataId=3, value=0.5),
            ],
            autoRemovalTiming=2,
            minTurns=2,
            maxTurns=4,
            removeAtBattleEnd=True,
        )
        for engine in ("mv", "mz"):
            with self.subTest(engine=engine):
                doc = self.parse(state, engine=engine)
                name, *messages = doc.units
                self.assertEqual(name.state_context, "")
                self.assertEqual(
                    [u.state_context.split(".")[0] for u in messages],
                    [
                        "Applied to actor",
                        "Applied to enemy",
                        "Ongoing status",
                        "Status removed",
                    ],
                )
                for unit in messages:
                    self.assertIn('State name: "霧"', unit.state_context)
                    self.assertIn(
                        "Reduced (default stat names): attack, agility.",
                        unit.state_context,
                    )
                    self.assertIn(
                        "Raised (default stat names): magic defense.",
                        unit.state_context,
                    )
                    self.assertIn("turn end (2-4 turns)", unit.state_context)
                    self.assertIn("Removed at battle end", unit.state_context)
                    self.assertEqual(unit.kind, "message")
                    self.assertEqual(unit.context, "states " + unit.key)

    def test_repeated_phrase_uses_its_own_state_and_no_unrelated_table(self):
        records = [
            dict(name="Mist", message1="changes", message2=""),
            dict(
                name="Rain",
                message1="changes",
                autoRemovalTiming=1,
                minTurns=1,
                maxTurns=1,
            ),
        ]
        doc = self.parse(*records)
        first, second = [u.state_context for u in doc.units if u.kind == "message"]
        self.assertIn('"Mist"', first)
        self.assertNotIn('"Rain"', first)
        self.assertIn('"Rain"', second)
        self.assertIn("action end (1 turn)", second)
        for table in ("Items", "Skills"):
            self.assertFalse(
                any(u.state_context for u in self.parse(*records, table=table).units)
            )

    def test_untrusted_fields_and_invalid_or_ambiguous_mechanics_are_omitted(self):
        state = dict(
            name='Fog"\n' + "x" * 5000,
            note="private note",
            script="private script",
            message1="changes",
            traits=[
                None,
                dict(code=21, dataId=2, value="private formula"),
                dict(code=21, dataId=True, value=0),
                dict(code=21, dataId=-1, value=0),
                dict(code=21, dataId=8, value=0),
                dict(code=21, dataId=4, value=False),
                dict(code=21, dataId=5, value=0.8),
                dict(code=21, dataId=5, value=1.2),
            ],
            autoRemovalTiming=True,
            minTurns=-1,
            maxTurns="private condition",
            removeAtBattleEnd="yes",
        )
        doc = self.parse(state, dict(message3="changes", traits={"code": 21}))
        ctx = doc.units[1].state_context
        self.assertLess(len(ctx), 140)
        self.assertIn(r'"Fog\" x', ctx)
        self.assertNotIn("\n", ctx)
        self.assertNotIn("private", ctx)
        self.assertNotIn("Raised", ctx)
        self.assertNotIn("Reduced", ctx)
        self.assertNotIn("remov", ctx.lower())
        self.assertEqual(doc.units[2].state_context, "Ongoing status.")
        self.assertEqual(json.loads(doc.render({}))[1], state)

    def test_draft_and_cache_identity_and_rendering_are_unchanged(self):
        doc = self.parse(dict(name="Storm", message1="changes", message4="clears"))
        old = replace(doc, units=[replace(u, state_context="") for u in doc.units])
        self.assertTrue(doc.units[1].state_context)
        self.assertEqual(doc.units, old.units)
        self.assertEqual(
            pipeline.index_rows({"States.json": doc}, "mv", "existing")[2],
            pipeline.index_rows({"States.json": old}, "mv", "existing")[2],
        )
        updated = doc.render({"/1/message4": " fades"})
        self.assertEqual(
            json.loads(updated)[1],
            dict(name="Storm", message1="changes", message4=" fades"),
        )


if __name__ == "__main__":
    unittest.main()

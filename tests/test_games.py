import tempfile, unittest, zipfile
from pathlib import Path
from rpgtranslate import games
from rpgtranslate import wolf_binary as wb


class Games(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.r = Path(d.name)

    def test_zip_rejections(self):
        for name in [
            "../file",
            "/tmp/escape",
            "A/../file",
            "a\\b",
            "C:drive",
            "NUL",
            "bad\nname",
        ]:
            z = self.r / "test.zip"
            with zipfile.ZipFile(z, "w") as f:
                f.writestr(name, "malicious")
            with self.assertRaises(ValueError), games.source(z):
                pass

    def test_link(self):
        (self.r / "link").symlink_to("elsewhere")
        with self.assertRaises(ValueError):
            games.manifest(self.r)

    def test_wrap(self):
        z = self.r / "plain.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("Demo/www/data/System.json", '{"advanced":{}}')
        with games.source(z) as root:
            info, _ = games.scan(root, inspect=False)
            self.assertEqual((info["engine"], info["layout"]), ("mz", "Demo/www"))

    def test_wolf(self):
        folder = self.r / "Data" / "MapData"
        folder.mkdir(parents=True)
        page = wb.Page(
            0,
            "",
            0,
            0,
            255,
            0,
            bytes(wb._CONDITIONS_SIZE),
            bytes(wb._MOVEMENT_SIZE),
            0,
            0,
            [],
            [
                wb.Command(101, [], 0, ["こんにちは"]),
                wb.Command(150, [], 0, ["caption"]),
            ],
            0,
            1,
            1,
        )
        path = folder / "Town.mps"
        wb.WolfMap(1, 1, 1, bytes(12), [wb.Event(1, "E", 0, 0, [page])]).write(path)
        info, docs = games.scan(self.r)
        self.assertEqual(info["engine"], "wolf")
        doc = next(iter(docs.values()))
        self.assertTrue(any("150" in warning for warning in doc.warnings))
        self.assertEqual(doc.render({}), path.read_bytes())
        path.write_bytes(doc.render({doc.units[0].key: "Welcome!"}))
        self.assertEqual(
            next(iter(games.scan(self.r)[1].values())).units[0].text, "Welcome!"
        )

    def test_wolf_mixed_case_schema(self):
        folder = self.r / "Data" / "BasicData"
        folder.mkdir(parents=True)
        schema = folder / "DATA.PROJECT"
        binary = folder / "Data.dat"
        fields = [
            wb.Field("Text", index_info=2000),
            wb.Field("Reference", type=1, index_info=2001),
        ]
        data = wb.WolfDatabase(
            [
                wb.DbType(
                    "Items",
                    fields,
                    [wb.DataRecord("Row", [], ["Herb", "Asset"])],
                    "",
                    2,
                )
            ]
        )
        data.write(schema, binary)
        original = schema.read_bytes()
        _, docs = games.scan(self.r)
        doc = docs["Data/BasicData/Data.dat"]
        self.assertEqual([u.text for u in doc.units], ["Herb"])
        binary.write_bytes(doc.render({doc.units[0].key: "Leaf"}))
        self.assertEqual(
            wb.WolfDatabase.read(schema, binary).types[0].data[0].string_values,
            ["Leaf", "Asset"],
        )
        self.assertEqual(schema.read_bytes(), original)

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import atm10_audit
from atm10_audit import Catalog, audit, book, quest_keys


def make_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data if isinstance(data, bytes) else data.encode("utf-8"))
    return buf.getvalue()


class TestCatalog(unittest.TestCase):
    def setUp(self):
        self.catalog = Catalog()

    def test_namespace_and_russian_layers(self):
        c = self.catalog
        c.add("a.jar", "assets/a/lang/en_us.json", b'{"a":"A","b":"B","c":"C"}')
        c.add("a.jar", "assets/a/lang/ru_ru.json", b'{"a":"r1"}')
        c.add("b.jar", "assets/b/lang/ru_ru.json", b'{"c":"r2"}')
        c.add("kubejs", "assets/a/lang/en_us.json", b'{"d":"D"}')
        c.add("kubejs", "assets/a/lang/ru_ru.json", b'{"b":"r3"}')
        c.add("pack", "assets/a/lang/ru_ru.json", b'{"a":"edited"}')
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            c.write(out)
            missing = json.loads((out / "missing.json").read_text())
            self.assertEqual(missing, {"a": {"c": "C", "d": "D"}})
            with zipfile.ZipFile(out / "ru_ru.zip") as z:
                ru = json.loads(z.read("assets/a/lang/ru_ru.json"))
                self.assertEqual(ru, {"a": "edited", "b": "r3"})
            other = json.loads((out / "other_namespaces.json").read_text())
            self.assertEqual(other, {"a": {"c": {"b": "r2"}}})
            with zipfile.ZipFile(out / "pack_en.zip") as z:
                work = json.loads(z.read("assets/a/lang/en_us.json"))
                self.assertEqual(work, {"a": "A", "c": "C", "d": "D"})

    def test_conflicts_recorded_without_changing_originals(self):
        c = self.catalog
        loc = "assets/test/lang/en_us.json"
        c.add("a.jar", loc, b'{"key":"a","key":"b"}')
        c.add("b.jar", loc, b'{"key":"c"}')
        c.add("b.jar", loc.replace("en_us", "ru_ru"), b'{"key":"v",}')
        self.assertEqual(c.en["test", "key"], "c")
        self.assertEqual([x["issue"] for x in c.issues], ["duplicate", "conflict", "invalid_json"])
        self.assertFalse(c.ru)


class TestNonLanguageResources(unittest.TestCase):
    def test_book_paths(self):
        en = book("assets/mod/patchouli_books/book/en_us/entries/first.json")
        ru = book("assets/mod/patchouli_books/book/ru_ru/entries/first.json")
        self.assertEqual(en[0:2], ru[0:2])
        self.assertEqual((en[2], ru[2]), ("en_us", "ru_ru"))
        en = book("assets/addon/ae2guide/a.md")
        ru = book("assets/addon/ae2guide/_ru_ru/a.md")
        self.assertEqual(en[:2], ru[:2])
        self.assertIsNone(book("assets/addon/ae2guide/_pt_br/a.md"))
        # Standard GuideME 1.21 path
        en = book("assets/powah/guides/powah/book/gen.md")
        ru = book("assets/powah/guides/powah/book/_ru_ru/gen.md")
        self.assertEqual(en[:2], ru[:2])
        self.assertEqual((en[0], en[2], ru[2]), ("guideme", "en_us", "ru_ru"))
        self.assertIsNone(book("assets/powah/guides/powah/book/_fr_fr/gen.md"))
        # Immersive Engineering manual
        en = book("assets/immersiveengineering/manual/en_us/coke.txt")
        ru = book("assets/immersiveengineering/manual/ru_ru/coke.txt")
        self.assertEqual(en[:2], ru[:2])
        self.assertEqual((en[0], en[2], ru[2]), ("ie_manual", "en_us", "ru_ru"))
        # Oracle Index
        en = book("assets/oracle_index/books/oritech/content/a.mdx")
        ru = book("assets/oracle_index/books/oritech/translated/ru_ru/content/a.mdx")
        self.assertEqual(en[:2], ru[:2])
        self.assertEqual((en[0], en[2], ru[2]), ("oracle_index", "en_us", "ru_ru"))
        self.assertIsNone(book("assets/oracle_index/books/oritech/translated/zh_cn/content/a.mdx"))
        # Ice and Fire bestiary
        en = book("assets/iceandfire/lang/bestiary/en_us_0/dragon.txt")
        ru = book("assets/iceandfire/lang/bestiary/ru_ru_0/dragon.txt")
        self.assertEqual(en[:2], ru[:2])
        self.assertEqual((en[0], en[2], ru[2]), ("bestiary", "en_us", "ru_ru"))

    def test_split_snbt_keys_skip_text_in_arrays(self):
        with tempfile.TemporaryDirectory() as t:
            chapter = Path(t) / "chapter.snbt"
            chapter.write_text('{\n\tquest.abc.title: "Title"\n\tquest.abc.quest_desc: [\n'
                               '\t\t"fake.key: ignored"\n\t]\n}\n')
            self.assertEqual(set(quest_keys([chapter])), {"quest.abc.title", "quest.abc.quest_desc"})
            with self.assertRaises(ValueError):
                quest_keys([chapter, chapter])

    def test_version_key_orders_maven_and_prerelease_versions(self):
        vk = atm10_audit.version_key
        self.assertLess(vk("0.0.16.46"), vk("0.0.50.97"))
        self.assertLess(vk("0.0.50.97"), vk("0.0.78.121"))
        self.assertLess(vk("0.3.7-beta.2"), vk("0.3.7"))
        self.assertLess(vk("0.3.7"), vk("0.3.9"))
        self.assertLess(vk("1.0.4"), vk("1.0.4-30"))
        self.assertLess(vk("1.0.4-30"), vk("1.0.5"))
        self.assertLess(vk("1.0.81+mc1.21.1"), vk("1.0.82+mc1.21.1"))

    def test_audit_reads_jarjar_books_data_and_quest_quality(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            mc = root / "mc"
            pack = root / "pack"
            out = root / "out"
            (mc / "mods").mkdir(parents=True)
            (mc / "kubejs/assets").mkdir(parents=True)
            (mc / "config/ftbquests/quests/lang/en_us").mkdir(parents=True)
            (mc / "config/ftbquests/quests/lang/ru_ru").mkdir(parents=True)
            (pack / "assets").mkdir(parents=True)
            (pack / "quests_ru").mkdir(parents=True)

            # Nested Jar-in-Jar: lib 1.0 (old) vs lib 2.0 (winning) which nests deep 1.0
            lib1 = make_zip({"assets/lib/lang/en_us.json": '{"old": "Old", "shared": "OldVal"}'})
            deep1 = make_zip({"assets/deep/lang/en_us.json": '{"deep_key": "Deep"}'})
            lib2_meta = json.dumps({"jars": [{
                "identifier": {"group": "g", "artifact": "deep"},
                "version": {"artifactVersion": "1.0"},
                "path": "META-INF/jarjar/deep-1.0.jar",
            }]})
            lib2 = make_zip({
                "assets/lib/lang/en_us.json": '{"shared": "NewVal", "added": "Added"}',
                "META-INF/jarjar/metadata.json": lib2_meta,
                "META-INF/jarjar/deep-1.0.jar": deep1,
            })
            meta1 = json.dumps({"jars": [{
                "identifier": {"group": "g", "artifact": "lib"},
                "version": {"artifactVersion": "1.0"},
                "path": "META-INF/jarjar/lib-1.0.jar",
            }]})
            meta2 = json.dumps({"jars": [{
                "identifier": {"group": "g", "artifact": "lib"},
                "version": {"artifactVersion": "2.0"},
                "path": "META-INF/jarjar/lib-2.0.jar",
            }]})
            (mc / "mods/a.jar").write_bytes(make_zip({
                "META-INF/jarjar/metadata.json": meta1,
                "META-INF/jarjar/lib-1.0.jar": lib1,
                "assets/mod/patchouli_books/b/en_us/entries/p.json": "{}",
                "assets/mod/guides/mod/guide/g.md": "# Guide",
                "assets/immersiveengineering/manual/en_us/m.txt": "Manual",
                "assets/oracle_index/books/o/content/x.mdx": "# Doc",
                "assets/iceandfire/lang/bestiary/en_us_0/d.txt": "Bestiary",
            }))
            (mc / "mods/b.jar").write_bytes(make_zip({
                "META-INF/jarjar/metadata.json": meta2,
                "META-INF/jarjar/lib-2.0.jar": lib2,
            }))
            # Patchouli translation placed under pack/data/
            p_ru = pack / "data/mod/patchouli_books/b/ru_ru/entries/p.json"
            p_ru.parent.mkdir(parents=True)
            p_ru.write_text("{}", encoding="utf-8")

            # FTB Quests: quoted key, single-line array matching multiline, length mismatch, type mismatch, empty EN
            (mc / "config/ftbquests/quests/lang/en_us/ch.snbt").write_text(
                '{\n'
                '\t"quest.1.title": "Hello"\n'
                '\tquest.2.desc: ["One", "Two"]\n'
                '\tquest.3.desc: ["A", "B"]\n'
                '\tquest.4.desc: "Scalar"\n'
                '\tquest.5.empty: ""\n'
                '}\n',
                encoding="utf-8",
            )
            (pack / "quests_ru/ru_ru.snbt").write_text(
                '{\n'
                '\t"quest.1.title": "Привет"\n'
                '\tquest.2.desc: [\n'
                '\t\t"Один"\n'
                '\t\t"Два"\n'
                '\t]\n'
                '\tquest.3.desc: ["А"]\n'
                '\tquest.4.desc: ["Список"]\n'
                '}\n',
                encoding="utf-8",
            )

            summary = audit(mc, out, pack=pack)
            missing = json.loads((out / "missing.json").read_text(encoding="utf-8"))
            self.assertEqual(missing, {
                "lib": {"shared": "NewVal", "added": "Added"},
                "deep": {"deep_key": "Deep"},
            })
            self.assertEqual(summary["lang"]["jarjar_loaded"], 2)
            self.assertEqual(summary["patchouli"]["missing_files"], [])
            self.assertEqual(summary["guideme"]["missing_files"], ["mod/guides/mod/guide/g.md"])
            self.assertEqual(summary["ie_manual"]["missing_files"], ["immersiveengineering/m.txt"])
            self.assertEqual(summary["oracle_index"]["missing_files"], ["o/content/x.mdx"])
            self.assertEqual(summary["bestiary"]["missing_files"], ["iceandfire/d.txt"])
            self.assertEqual(summary["quests"]["missing"], 1)
            self.assertEqual(summary["quests"]["empty_en_missing"], 1)
            self.assertEqual(summary["quests"]["type_mismatches"], 1)
            self.assertEqual(summary["quests"]["list_length_mismatches"], 1)
            q_details = json.loads((out / "quests.json").read_text(encoding="utf-8"))
            self.assertEqual(q_details["type_mismatches"], ["quest.4.desc"])
            self.assertEqual(q_details["list_length_mismatches"], {"quest.3.desc": {"en": 2, "ru": 1}})

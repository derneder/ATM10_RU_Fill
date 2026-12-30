import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from atm10_audit import Catalog, book, quest_keys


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

    def test_split_snbt_keys_skip_text_in_arrays(self):
        with tempfile.TemporaryDirectory() as t:
            chapter = Path(t) / "chapter.snbt"
            chapter.write_text('{\n\tquest.abc.title: "Title"\n\tquest.abc.quest_desc: [\n'
                               '\t\t"fake.key: ignored"\n\t]\n}\n')
            self.assertEqual(set(quest_keys([chapter])), {"quest.abc.title", "quest.abc.quest_desc"})
            with self.assertRaises(ValueError):
                quest_keys([chapter, chapter])

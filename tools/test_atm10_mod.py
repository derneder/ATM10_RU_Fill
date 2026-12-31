"""Small fixtures for the single-file NeoForge translation build."""
import unittest
from hashlib import sha256

import atm10_mod as mod


class ModResourcesTest(unittest.TestCase):
    def test_patch_keeps_kubejs_line_numbers_and_skips_comments(self):
        before = '// author\r\n import x\r\n  \r\nfoo()\r\n  "Hi"\r\n'
        after = before.replace('"Hi"', 'Text.translatable("greeting")')
        patch = mod.script_patch(before, after)
        self.assertEqual(patch["lines"], {4: '  Text.translatable("greeting")'})
        self.assertEqual(patch["sha256"], sha256(b'\n\n\nfoo()\n  "Hi"').hexdigest())
        self.assertEqual(patch, mod.script_patch(before.replace('\r', ''), after.replace('\r', '')))

    def test_script_shape_change_stops_build(self):
        with self.assertRaises(ValueError):
            mod.script_patch("foo()\n", "foo()\nbar()\n")

    def test_quest_text_keeps_arrays_and_discards_retired_rows(self):
        expected = {"title": "Quest", "description": ["One", "", "Two"], "unused": ""}
        ru = {"title": "Задание", "description": ["Раз", "", "Два"], "retired": "Старое"}
        result = mod.quest_text(expected, ru, {"reward": "Награда"})
        self.assertEqual(result["strings"], {"title": "Задание", "reward": "Награда"})
        self.assertEqual(result["lists"], {"description": ["Раз", "", "Два"]})

    def test_missing_empty_or_wrong_type_quest_text_stops_build(self):
        for ru in ({}, {"a": ""}, {"a": ["Строка"]}):
            with self.subTest(ru=ru), self.assertRaises(ValueError):
                mod.quest_text({"a": "Title"}, ru, {})
        with self.assertRaises(ValueError):
            mod.quest_text({"a": "Title"}, {"a": "Текст"}, {"a": "Дубликат"})

    def test_data_delta_contains_only_text_changes(self):
        before = {"name": {"text": "Book", "color": "white"}, "pool": [{"count": 2, "title": "Milk"}]}
        after = {"name": {"translate": "book", "fallback": "Book", "color": "white"},
                 "pool": [{"count": 2, "title": {"translate": "milk", "fallback": "Milk"}}]}
        self.assertEqual(mod.text_changes(before, after), [
            {"path": ["name"], "key": "book"}, {"path": ["pool", 0, "title"], "key": "milk"}])
        after["pool"][0]["count"] = 5
        with self.assertRaises(ValueError):
            mod.text_changes(before, after)
        after["pool"][0]["count"] = 2
        after["name"]["color"] = "red"
        with self.assertRaises(ValueError):
            mod.text_changes(before, after)


if __name__ == "__main__":
    unittest.main()

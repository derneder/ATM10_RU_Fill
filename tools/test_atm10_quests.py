import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import atm10_quests as quests
from atm10_audit import quest_entries


class QuestOverlayTests(unittest.TestCase):
    def test_only_hover_changes_and_preserves_english_fallback(self):
        caption = "Pilpoh's Time Crystal Automation Tutorial"
        key = "bukvar.quests.hover.time_crystal"
        source = ('\thover: ["' + caption + '"]\r\n\tclick: "url"\r\n'
                  '\titem: { "minecraft:custom_name": "Crushers" }\r\n')
        result, keys = quests.localize(source, {caption: key})
        self.assertEqual(keys, [key])
        line = result.split("\r\n")[0]
        self.assertEqual(json.loads(json.loads(line.split(": ", 1)[1])[0]),
                         {"translate": key, "fallback": caption})
        self.assertEqual(result[len(line):], source[source.index("\r\n"):])

    def test_no_silent_fallback_for_unknown_image(self):
        with self.assertRaisesRegex(ValueError, "New text"):
            quests.localize('hover: ["New text"]', {})

    def test_only_pinned_chapters_and_no_replacing_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / quests.CHAPTERS / "test.snbt"
            path.parent.mkdir(parents=True)
            data = b'{\r\n\thover: ["Water Tank"]\r\n}\r\n'
            path.write_bytes(data)
            output = root / "patch.zip"
            with patch.object(quests, "IMAGES", {"test": (sha256(data).hexdigest(), 1)}), \
                 patch.object(quests, "hover_keys", return_value={"Water Tank": "bukvar.quests.hover.tank"}):
                quests.build(root, output)
                with ZipFile(output) as archive:
                    self.assertIsNone(archive.testzip())
                    self.assertEqual(set(archive.namelist()), {path.relative_to(root).as_posix(), *quests.ADDITIONS})
                    self.assertIn(b"bukvar.quests.hover.tank", archive.read(path.relative_to(root).as_posix()))
                with self.assertRaises(FileExistsError):
                    quests.build(root, output)
                path.write_bytes(data + b"\n")
                with self.assertRaisesRegex(ValueError, "test.snbt"):
                    quests.build(root, root / "unsafe.zip")
                self.assertFalse((root / "unsafe.zip").exists())

    def test_dictionaries_and_additive_files(self):
        self.assertEqual(len(quests.hover_keys()), 37)
        self.assertEqual(sum(count for _, count in quests.IMAGES.values()), 39)
        self.assertEqual(len(quests.ADDITIONS), 2)
        for name, path in quests.ADDITIONS.items():
            self.assertTrue(name.startswith(("config/ftbquests/quests/lang/ru_ru/", "kubejs/client_scripts/")))
            self.assertGreater(path.stat().st_size, 0)

    def test_bad_labels_are_rejected_before_building(self):
        entry = {"bukvar.quests.hover.title": "Title"}
        for invalid in [None, 42, [], {}, " ", "%s"]:
            with self.subTest(value=invalid), patch.object(
                quests, "language_object", side_effect=[entry, {next(iter(entry)): invalid}]
            ), self.assertRaises(ValueError):
                quests.hover_keys()

    def test_extra_titles_do_not_override_the_base_translation(self):
        base = quest_entries([quests.ROOT / "pack/quests_ru/ru_ru.snbt"])
        extra = quest_entries([quests.SOURCE / "bukvar_quests.snbt"])
        self.assertEqual(len(extra), 37)
        self.assertFalse(base.keys() & extra.keys())
        for key, (_, value) in extra.items():
            self.assertRegex(key, r"^(?:reward|task)\.[0-9A-F]{16}\.title$")
            self.assertRegex(value, "[А-Яа-яЁё]")

import json
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import atm10_kubejs as kjs


class TestKubeScripts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lang = self.root / "lang"
        self.lang.mkdir()
        self.mc = self.root / "minecraft"
        self.script = self.mc / "kubejs/client_scripts/tooltips.js"
        self.script.parent.mkdir(parents=True)
        self.archive = self.root / "scripts.zip"
        self.key = "bukvar.atm10.test"
        self.save("en_us", {self.key: "Original"})
        self.save("ru_ru", {self.key: "Перевод"})
        self.contents = b'  Text.of("Original"),\r\n'
        self.script.write_bytes(self.contents)
        inputs = {"client_scripts/tooltips.js": (sha256(self.contents).hexdigest(), 1)}
        changes = patch.object(kjs, "SCRIPTS", inputs)
        changes.start()
        self.addCleanup(changes.stop)

    def save(self, locale, data):
        (self.lang / f"{locale}.json").write_text(json.dumps(data), encoding="utf-8")

    def build(self):
        kjs.build(self.mc, self.lang, self.archive)

    def test_build_keeps_reference_fallback_and_line_endings(self):
        self.build()
        with ZipFile(self.archive) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), ["kubejs/client_scripts/tooltips.js"])
            self.assertEqual(z.read(z.namelist()[0]),
                             b'  Text.translatableWithFallback("bukvar.atm10.test", "Original"),\r\n')
        self.assertEqual(self.script.read_bytes(), self.contents)
        with self.assertRaises(FileExistsError):
            self.build()

    def test_only_component_positions_and_matching_literals_change(self):
        text = ('// Text.of("Original")\n'
                'event.add("Original", [\n'
                '  Text.red("Original"),\n'
                "  Text.green('Original'),\n"
                '  Text.of("§0███"),\n'
                '  "Original"\n'
                '])\n'
                'player.statusMessage = "Original"\n')
        result, keys = kjs.localize(text, {"Original": self.key})
        component = 'Text.translatableWithFallback("bukvar.atm10.test", "Original")'
        self.assertEqual(keys, [self.key] * 4)
        self.assertEqual(result, ('// Text.of("Original")\nevent.add("Original", [\n'
                                  f'  Text.red({component}),\n'
                                  """  Text.green(Text.translatableWithFallback("bukvar.atm10.test", 'Original')),\n"""
                                  '  Text.of("§0███"),\n'
                                  f'  {component}\n])\nplayer.statusMessage = {component}\n'))

    def test_escaped_quotes_in_both_literal_styles(self):
        text = r"""Text.of('§7The \"boss\".')""" + "\n" + r'''Text.of("§7The \"boss\".")'''
        result, keys = kjs.localize(text, {'§7The "boss".': self.key})
        self.assertEqual(keys, [self.key, self.key])
        self.assertEqual(result.replace('Text.translatableWithFallback("bukvar.atm10.test", ', 'Text.of('), text)

    def test_no_archive_for_another_version_or_edited_scripts(self):
        self.script.write_bytes(self.contents + b'// personal change\n')
        with self.assertRaisesRegex(ValueError, "tooltips.js"):
            self.build()
        self.assertFalse(self.archive.exists())

    def test_no_partial_output_if_a_key_is_missing_or_unused(self):
        for en, ru in [
            ({self.key: "Original"}, {}),
            ({self.key: "Missing"}, {self.key: "Текст"}),
            ({self.key: "Original", "bukvar.atm10.other": "Not found"},
             {self.key: "Текст", "bukvar.atm10.other": "Другое"}),
            ({self.key: "Original"}, {self.key: "§cТекст"}),
            ({self.key: "Original"}, {self.key: ""}),
        ]:
            with self.subTest(en=en, ru=ru):
                self.save("en_us", en)
                self.save("ru_ru", ru)
                with self.assertRaises(ValueError):
                    self.build()
                self.assertFalse(self.archive.exists())

    def test_duplicate_original_cannot_choose_between_two_keys(self):
        self.save("en_us", {self.key: "Original", "bukvar.atm10.alt": "Original"})
        self.save("ru_ru", {self.key: "Перевод", "bukvar.atm10.alt": "Другой текст"})
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(self.archive.exists())

    def test_bad_language_file_reports_which_input_failed(self):
        for invalid in ("[]", '{"a": 1, "a": 2}', r'{"a": "\ud800"}'):
            with self.subTest(invalid=invalid):
                (self.lang / "ru_ru.json").write_text(invalid, encoding="utf-8")
                with self.assertRaisesRegex(kjs.InputError, "ru_ru.json"):
                    self.build()
                self.assertFalse(self.archive.exists())


class TestATMLocalization(unittest.TestCase):
    def test_pack_has_paired_script_messages(self):
        self.assertEqual(len(kjs.translations(kjs.LANG)), 79)

    @unittest.skipUnless((kjs.REFERENCE / "kubejs").is_dir(), "ATM10 8.8 reference unavailable")
    def test_reference_scripts_change_only_at_expected_messages(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "scripts.zip"
            kjs.build(kjs.REFERENCE, kjs.LANG, path)
            with ZipFile(path) as z:
                self.assertEqual(set(z.namelist()), {"kubejs/" + name for name in kjs.SCRIPTS})
                for name, (_, count) in kjs.SCRIPTS.items():
                    source = (kjs.REFERENCE / "kubejs" / name).read_bytes().splitlines(True)
                    result = z.read("kubejs/" + name).splitlines(True)
                    self.assertEqual(len(source), len(result))
                    changes = [b for a, b in zip(source, result) if a != b]
                    self.assertEqual(len(changes), count)
                    self.assertTrue(all(b"Text.translatableWithFallback(" in line for line in changes))

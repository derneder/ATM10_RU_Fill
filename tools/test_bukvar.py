import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

import bukvar


class TestTokenChecks(unittest.TestCase):
    def test_patchouli_external_link_has_a_translatable_caption(self):
        source = "$(l:https://example.org/wiki/altar)Click here.$()"
        target = "$(l:https://example.org/wiki/altar)Подробное руководство.$()"
        self.assertEqual(bukvar.token_checks(source, target, "mysticalagriculture"), [])
        self.assertIn("url", bukvar.token_checks(source, target.replace("/altar", "/other"), "test"))
        self.assertIn("url", bukvar.token_checks("https://a.org/a(b)c", "https://a.org/a(b)d", "test"))

    def test_literal_labels_are_translatable_but_tags_must_survive(self):
        for en, ru in [
            ("<Press Shift>", "<Нажмите Shift>"), ("<None>", "<Нет>"),
            ("<Laser stored!>", "<Лазер сохранён!>"), ("%s <page %s / %s>", "%s <страница %s / %s>"),
            ("<key:jump> here", "здесь <key:jump>"),
        ]:
            with self.subTest(en=en):
                self.assertEqual(bukvar.token_checks(en, ru, "test"), [])
        for en, ru in [
            ("<b>Hit</b>", "<i>Удар</i>"), ("<br>", ""), ("<icon:mod:jump>", "<icon:mod:fly>"),
            ('<Icon src="a"/>', '<Icon src="b"/>'), ("<thing>text</thing>", "текст"),
        ]:
            with self.subTest(en=en):
                self.assertIn("tag", bukvar.token_checks(en, ru, "test"))

    def test_carts_slots_and_plural_forms(self):
        check = lambda a, b: bukvar.token_checks(a, b, "stevescarts")
        self.assertEqual(check("[%1] [%2:item|items]", "[%2:предмета|предметов] — [%1]"), [])
        self.assertEqual(check("[%1->Left|Right]", "[%1->Слева|Справа]"), [])
        for en, ru in [("[%1]", "[%2]"), ("[%1] [%1]", "[%1]"), ("[%1->Yes|No]", "[%1->Да]"),
                       ("[%1:unit|units]", "[%1->ед.|ед.]")]:
            with self.subTest(en=en):
                self.assertIn("bracket_slot", check(en, ru))

    def test_resources_and_control_hints(self):
        self.assertEqual(bukvar.token_checks("sneak:allow center-connectors.", "крадучись — разрешить.",
                                             "redstonepen"), [])
        for key in ["minecraft:stone", "my_mod:dir/file.ext", "c:ores/iron", "mod:ore", "neovitae:gem"]:
            with self.subTest(key=key):
                self.assertIn("resource_id", bukvar.token_checks("See " + key, "См. блок", "test"))

    def test_numbered_formatters(self):
        check = lambda a, b: bukvar.token_checks(a, b, "test")
        self.assertEqual(check("%s: %d", "%2$d — %1$s"), [])
        self.assertIn("printf_arguments", check("%s: %d", "%d — %s"))
        self.assertEqual(check("{0,number,#.##} {1}", "{1} {0,number,#.##}"), [])
        for v in ("{0,number,#.##}", "{1,date,short}", "{2, time, long}", "{0,number,integer}",
                  "{name}", "${SHOW_DETAILS}", "{{mod}}"):
            with self.subTest(v=v):
                self.assertIn("variable", check(v, "текст"))
        self.assertIn("variable", check("{0,number,integer}", "{0,number,percent}"))

    def test_choice_text_can_change_but_its_limits_and_arguments_cannot(self):
        source = "{1,choice,1#Small|2≤Medium|4≤Large|8≤Huge} {0}"
        good = "{1,choice,1#Маленький|2≤Средний|4≤Большой|8≤Огромный} {0}"
        self.assertEqual(bukvar.token_checks(source, good, "jade"), [])
        for bad in [good.replace("8≤", "7≤"), good.replace("1,choice", "0,choice"),
                    good.replace("2≤", "2#"), good.replace("{0}", "")]:
            self.assertIn("variable", bukvar.token_checks(source, bad, "jade"))
        self.assertIn("variable", bukvar.token_checks("{0,choice,1#One|2#{1} items}",
                                                     "{0,choice,1#Один|2#{2} предмета}", "test"))

    def test_closed_spans_can_move_but_formatting_must_stay_balanced(self):
        check = lambda a, b: bukvar.token_checks(a, b, "integrateddynamics")
        original = "&oAddition&r &2Operator&0"
        self.assertEqual(check(original, "&2Оператор&0 «&oСложение&r»"), [])
        for value in ("&2Оператор&0", "&2Оператор&r &oСложение&0", "&0Оператор&2 &oСложение&r"):
            self.assertIn("amp_style_sequence", check(original, value))
        self.assertIn("amp_style_sequence", bukvar.token_checks("&aHello", "Привет", "advancedperipherals"))
        self.assertEqual(check("https://a.com/?f=2&a=1", "https://a.com/?f=2&a=1"), [])

    def test_book_colors_and_line_breaks(self):
        en = "[#](8B0000)Text[#]()"
        self.assertEqual(bukvar.token_checks(en, "[#](8b0000)Текст[#]()", "neovitae"), [])
        for ru in ("Текст", "[#](8B0000)Текст", "[#](123456)Текст[#]()", "[#]()[#](8B0000)Текст"):
            self.assertIn("book_color", bukvar.token_checks(en, ru, "modonomicon"))
        self.assertIn("line_breaks", bukvar.token_checks("a\nb", "текст", "test"))
        self.assertIn("literal_backslash_n", bukvar.token_checks(r"a\nb", "текст", "test"))


class TestCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args, status=0):
        proc = subprocess.run([sys.executable, "-IB", bukvar.__file__, *args], cwd=self.root,
                              capture_output=True, encoding="utf-8")
        self.assertEqual(proc.returncode, status, proc.stderr or proc.stdout)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def write_lang(self, name, locale, content):
        path = self.root / name
        lang = path / "assets/example/lang"
        lang.mkdir(parents=True, exist_ok=True)
        (lang / f"{locale}.json").write_text(json.dumps(content), encoding="utf-8")
        return path

    def test_nested_chat_components_preserve_arguments_and_metadata(self):
        en = ["", {"text": "Click %s", "color": "gray"}, {"index": 0, "bold": True}]
        ru = ["", {"color": "gray", "text": "Нажмите %s"}, {"bold": True, "index": 0}]
        cases = {
            "valid": ru, "color": ["", {**ru[1], "color": "red"}, ru[2]],
            "index": ["", ru[1], {"bold": True, "index": 1}],
            "bool": ["", ru[1], {"bold": 1, "index": 0}],
            "missing": ru[:-1], "placeholder": ["", {**ru[1], "text": "Нажмите"}, ru[2]],
            "type": "Упрощённая строка", "field": ["", ru[1], {"bold": True}],
        }
        source = self.write_lang("source", "en_us", dict.fromkeys(cases, en))
        target = self.write_lang("target", "ru_ru", cases)
        result = self.cli("qa", "--en", source, "--ru", target, status=1)
        self.assertEqual(result["errors"], len(cases) - 1)
        self.assertEqual(result["counts"]["structured_compared"], len(cases))
        keys = {r["key"]: r["codes"] for r in result["issues"] if r["severity"] == "error"}
        self.assertEqual(set(keys), cases.keys() - {"valid"})
        self.assertIn("printf_arguments", keys["placeholder"])

    def test_plan_needs_real_baseline_or_explicit_missing_only(self):
        old = self.write_lang("old", "en_us", {"x": "Cost 20"})
        new = self.write_lang("new", "en_us", {"x": "Cost 30", "y": "New"})
        target = self.write_lang("target", "ru_ru", {"x": "Цена 20"})
        args = ["plan", "--new-en", new, "--ru", target]
        bad = self.cli(*args, "--run", "bad", "--old-en", new, status=2)
        self.assertIn("--missing-only", bad)
        self.assertFalse((self.root / "bad").exists())
        self.assertEqual(self.cli(*args, "--run", "diff", "--old-en", old)["counts"]["changed_en"], 1)
        result = self.cli(*args, "--run", "missing", "--missing-only")
        self.assertEqual(result["counts"]["missing_ru"], 1)
        self.assertNotIn("retained_ru", result["counts"])

    def test_snapshot_reads_selected_nested_versions_and_preserves_strict_mode(self):
        from test_atm10_audit import make_zip
        mods = self.root / "mods"
        mods.mkdir()
        name = "assets/test/lang/en_us.json"
        for version in ("1.10", "1.9"):
            path = "META-INF/jarjar/lib.jar"
            metadata = {"jars": [{"identifier": {"group": "g", "artifact": "a"},
                                  "version": {"artifactVersion": version}, "path": path}]}
            (mods / f"{version}.jar").write_bytes(make_zip({
                path: make_zip({name: json.dumps({"value": version})}),
                "META-INF/jarjar/metadata.json": json.dumps(metadata),
            }))
        args = ["snapshot", "--jar-dir", mods]
        self.cli(*args, "--out", "snapshot.zip")
        with zipfile.ZipFile(self.root / "snapshot.zip") as z:
            self.assertEqual(json.loads(z.read(name)), {"value": "1.10"})
        (mods / "bad.jar").write_bytes(make_zip({name: '{"dup":"a","dup":"b"}'}))
        self.assertIn("duplicate", self.cli(*args, "--out", "bad.zip", status=2))

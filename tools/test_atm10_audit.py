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

    def test_book_fallback_keys_from_pack_do_not_inflate_kubejs(self):
        loc = "assets/test/lang/en_us.json"
        self.catalog.add("a.jar", loc, b'{"a":"A"}')
        self.catalog.add("kubejs", loc, b'{"b":"B"}')
        self.catalog.add("pack", loc, b'{"a":"Edit","book.chapter.title":"C"}')
        with tempfile.TemporaryDirectory() as t:
            result = self.catalog.write(Path(t))
        self.assertEqual(result["kubejs_only_keys"], 1)
        self.assertEqual(result["pack_only_keys"], 1)
        self.assertEqual(result["total"], 3)


class TestNonLanguageResources(unittest.TestCase):
    def test_legacy_oracle_translation_paths(self):
        base = "assets/oracle_index/books/mffs/"
        for path in ("introduction.mdx", ".content/ingredients/steel_compound.mdx"):
            self.assertEqual(book(base + ".translated/ru_ru/" + path),
                             ("oracle_index", "mffs/" + path, "ru_ru"))
            self.assertIsNone(book(base + ".translated/fr_fr/" + path))
        self.assertIsNone(book(base + ".translated/broken.md"))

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


def embed(artifacts):
    files = {}
    meta = []
    for name, version, raw in artifacts:
        path = f"META-INF/jarjar/{name}.jar"
        files[path] = raw
        meta.append({"identifier": {"group": "test", "artifact": name},
                     "version": {"artifactVersion": version}, "path": path})
    files["META-INF/jarjar/metadata.json"] = json.dumps({"jars": meta})
    return make_zip(files)


class TestNestedJars(unittest.TestCase):
    def test_descendants_of_a_superseded_version_are_not_loaded(self):
        old = embed([("stale", "1", make_zip({}))])
        other = embed([("child", "2", make_zip({}))])
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "x.jar"
            path.write_bytes(embed([("child", "1", old), ("parent", "1", other)]))
            jars = atm10_audit.resolve_jarjar([path])
        self.assertEqual(len(jars), 2)
        self.assertFalse(any("stale.jar" in label for label, _ in jars))

    def test_declared_fabric_nested_jar_is_not_confused_with_unrelated_archives(self):
        path = "META-INF/jars/helper.jar"
        raw = make_zip({"fabric.mod.json": '{"id":"helper","version":"2.1"}'})
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / "example.jar"
            root.write_bytes(make_zip({
                path: raw, "META-INF/jars/unlisted.jar": make_zip({}),
                "fabric.mod.json": json.dumps({"jars": [{"file": path}]}),
            }))
            self.assertEqual(atm10_audit.resolve_jarjar([root]), [(f"example.jar!{path}", raw)])


class TestSourceChanges(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.root, self.mc, self.pack = root, root / "mc", root / "custom-pack"
        self.en = self.mc / "config/ftbquests/quests/lang/en_us/ch.snbt"
        self.ru = self.pack / "quests_ru/ru_ru.snbt"
        self.en.parent.mkdir(parents=True)
        self.ru.parent.mkdir(parents=True)
        self.en.write_text('{\n t: "Name"\n a: ["Unchanged"]\n b: "Quest"\n c: ""\n}\n', encoding="utf-8")
        self.ru.write_text('{\n t: "Name"\n a: ["Unchanged"]\n b: " "\n}\n', encoding="utf-8")
        (self.mc / "mods").mkdir()
        self.jar = self.mc / "mods/mod.jar"
        self.files = {
            "assets/mod/lang/en_us.json": '{"k":"Cost 20","old":"Removed"}',
            "assets/mod/ae2guide/a.md": "Hello\r\n",
            "assets/mod/ae2guide/_ru_ru/a.md": "Hello\n",
            "assets/mod/patchouli_books/b/en_us/page.json": '{"text":"Hello","title":"X"}',
            "assets/herbsandharvest/books/cover.json":
                '{"pages":[{"title":"mod.book.title","summary":"English title",'
                '"elements":[{"literal_text":"Read me"}]},{"summary":"mod.book.subtitle"}]}',
        }
        self.jar.write_bytes(make_zip(self.files))
        lang = self.pack / "assets/mod/lang/ru_ru.json"
        lang.parent.mkdir(parents=True)
        lang.write_text('{"k":"Цена 20"}', encoding="utf-8")

    def test_equal_quest_text_empty_values_book_literals_and_pack_provenance(self):
        out = self.root / "current"
        result = audit(self.mc, out, pack=self.pack)
        with zipfile.ZipFile(out / "pack_en.zip") as z:
            self.assertIn("k", json.loads(z.read("assets/mod/lang/en_us.json")))
        detail = json.loads((out / "quests.json").read_bytes())
        self.assertEqual(detail["same_as_en"], ["a", "t"])
        self.assertEqual(detail["empty_ru"], ["b"])
        self.assertEqual(result["quests"]["missing_nonempty"], 0)
        self.assertEqual(result["guideme"]["same_as_en"], ["mod/a.md"])
        self.assertEqual(result["inline_books"]["text_fields"], 2)
        inline = json.loads((out / "inline_books.json").read_bytes())
        self.assertEqual(inline["assets/herbsandharvest/books/cover.json"]["references"],
                         {"pages[1].summary": "mod.book.subtitle"})

    def test_localized_chapter_does_not_replace_the_original_for_comparisons(self):
        old, new = self.root / "old", self.root / "new"
        audit(self.mc, old, pack=self.pack)
        name = "assets/herbsandharvest/books/cover.json"
        override = self.pack / name
        override.parent.mkdir(parents=True)
        override.write_text('{"pages":[{"summary":"book.cover.summary","elements":'
                            '[{"type":"text","literal_text":null,"text":"book.cover.body"}]}]}')
        result = audit(self.mc, new, pack=self.pack, baseline=old)
        self.assertEqual(result["changes"]["inline_books"]["changed_en"], 0)
        self.assertEqual(result["inline_books"]["text_fields"], 0)
        current = json.loads((new / "inline_books.json").read_bytes())[name]
        self.assertEqual(current["references"]["pages[0].elements[0].text"], "book.cover.body")
        self.files[name] = self.files[name].replace("Read me", "New instructions")
        self.jar.write_bytes(make_zip(self.files))
        changed = audit(self.mc, self.root / "changed", pack=self.pack, baseline=old)
        self.assertEqual(changed["changes"]["inline_books"]["changed_en"], 1)

    def test_old_english_scope_includes_previous_native_translations(self):
        # A mod stopped supplying its own RU value. It was outside the original
        # workload but its English key should still be used by the new plan.
        old, new = self.root / "old", self.root / "new"
        self.files["assets/mod/lang/ru_ru.json"] = '{"old":"Из мода"}'
        self.jar.write_bytes(make_zip(self.files))
        audit(self.mc, old, pack=self.pack)
        self.files.pop("assets/mod/lang/ru_ru.json")
        self.files["assets/mod/lang/en_us.json"] = '{"old":"Edited"}'
        self.jar.write_bytes(make_zip(self.files))
        audit(self.mc, new, pack=self.pack, baseline=old)
        with zipfile.ZipFile(new / "baseline_pack_en.zip") as z:
            self.assertEqual(json.loads(z.read("assets/mod/lang/en_us.json")), {"old":"Removed","k":"Cost 20"})

    def test_compare_two_snapshots_with_distinct_values_and_json_whitespace(self):
        old = self.root / "old"
        audit(self.mc, old, pack=self.pack)
        self.files.update({
            "assets/mod/lang/en_us.json": '{"k":"Cost 30","new":"Added"}',
            "assets/mod/ae2guide/a.md": "Revised",
            "assets/mod/patchouli_books/b/en_us/page.json": '{ "title": "X", "text": "Hello" }',
        })
        self.jar.write_bytes(make_zip(self.files))
        self.en.write_text('{\n t: "Different"\n}\n', encoding="utf-8")
        new = self.root / "new"
        audit(self.mc, new, pack=self.pack, baseline=old)
        changes = json.loads((new / "changes.json").read_bytes())
        self.assertEqual(changes["lang"]["changed_en"], {"mod": ["k"]})
        self.assertEqual(changes["lang"]["added"], {"mod": ["new"]})
        self.assertEqual(changes["lang"]["removed"], {"mod": ["old"]})
        self.assertEqual(changes["quests"]["changed_en"], ["t"])
        self.assertEqual(changes["guideme"]["changed_en"], ["mod/a.md"])
        self.assertEqual(changes["patchouli"]["changed_en"], [])
        before = (old / "summary.json").read_bytes()
        with self.assertRaises(ValueError):
            audit(self.mc, old, pack=self.pack, baseline=old)
        self.assertEqual((old / "summary.json").read_bytes(), before)

    def test_ftb_multiline_array_trailing_commas_and_bom(self):
        self.en.write_text('{\n "k": [\n "one",\n "two"\n ],\n b: "last",\n}\n', encoding="utf-8-sig")
        entries = atm10_audit.quest_entries([self.en])
        self.assertEqual(entries["k"][1], ["one", "two"])
        self.assertEqual(entries["b"][1], "last")

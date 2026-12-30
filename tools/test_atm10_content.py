import copy
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

import atm10_content as content


class LocalizedContentTests(unittest.TestCase):
    def test_components_keep_styles_and_unrelated_data(self):
        value = {"name": "Brew", "count": 2, "ingredients": ["Brew"],
                 "lore": [{"italic": False, "text": "Brew", "color": "aqua"}],
                 "id": "Brew", "nested": {"minecraft:item_name": "Brew"}}
        before = copy.deepcopy(value)
        used = []
        result = content.localize_json(value, {"Brew": "test.brew"}, used)
        component = {"translate": "test.brew", "fallback": "Brew"}
        self.assertEqual(value, before)
        self.assertEqual(result, {**before, "name": component,
                                  "nested": {"minecraft:item_name": component},
                                  "lore": [dict(component, italic=False, color="aqua")]})
        self.assertEqual(used, ["test.brew"] * 3)

    def test_silent_gear_and_existing_translation(self):
        value = {"extra_wiki_lines": ["  - Fireproof"], "name": {"translate": "old", "fallback": "Brew"}}
        result = content.localize_json(value, {"  - Fireproof": "trait.fire", "Brew": "item.brew"}, [])
        self.assertEqual(result["name"], value["name"])
        self.assertEqual(result["extra_wiki_lines"], [{"translate": "trait.fire", "fallback": "  - Fireproof"}])

    def test_chat_component_keeps_the_styled_argument(self):
        original = 'Text.of("Version ").append(Text.green(cfLatestVersion)).append(" is already available!")'
        raw = 'foo(' + original + ')\r\n'
        result = content.localize_script(raw, {"Version %s is already available!": "test.version"}, {}, [])
        self.assertEqual(result, 'foo(Text.translatableWithFallback("test.version", '
                                 '"Version %s is already available!", Text.green(cfLatestVersion)))\r\n')

    def test_vault_key_is_display_only_and_notes_are_combined(self):
        names = defaultdict(dict)
        keys = {"Vault": "bukvar.loot.name.vault", "Note": "bukvar.loot.lore.note"}
        entry = {"name": "minecraft:trial_key", "functions": [{"name": [{"text": "Vault"}]}]}
        table = {"pools": [{"entries": [entry]}]}
        self.assertTrue(content.loot_names(table, keys, names))
        entry["functions"].append({"lore": [{"text": "Note"}]})
        self.assertTrue(content.loot_names(table, keys, names))
        self.assertEqual(names["minecraft:trial_key"]["Vault"], keys)
        entry["name"] = "minecraft:potion"
        self.assertFalse(content.loot_names(table, keys, names))

    def test_new_and_old_loot_do_not_mix_in_one_overridden_table(self):
        table = {"pools": [{"entries": [
            {"name": item, "functions": [{"name": "Vault"}]}
            for item in ["minecraft:potion", "minecraft:ominous_trial_key"]
        ]}]}
        with self.assertRaisesRegex(ValueError, "mix"):
            content.loot_names(table, {"Vault": "bukvar.loot.name.vault"}, defaultdict(dict))

    def test_simple_notifications_keep_a_literal_english_fallback(self):
        source = 'event.respond(Text.yellow("Hello"))'
        result = content.localize_script(source, {"Hello": "bukvar.notice.greeting"}, {}, [])
        self.assertEqual(result, 'event.respond(Text.yellow(Text.translatableWithFallback('
                                 '"bukvar.notice.greeting", "Hello")))')

    def test_version_gate_before_writing(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "script.js"
            path.write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "script.js"):
                content.checked(path.read_bytes(), sha256(b"original").hexdigest(), path)

    def test_dictionaries_and_manifest(self):
        en, ru = content.messages()
        self.assertEqual(en.keys(), ru.keys())
        self.assertEqual(len(en), len(set(en.values())))
        self.assertEqual(len(content.inputs()["scripts"]), 4)

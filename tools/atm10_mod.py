"""Generate read-only overlays for the Bukvar NeoForge mod from the pinned ATM10 8.8 files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import atm10_content as content
import atm10_kubejs as kube
import atm10_quests as quests
from atm10_audit import quest_entries, _is_empty_quest_value


def script_patch(before, after):
    # ScriptFile's constructor strips comments/imports while retaining their line numbers.
    def lines(text):
        return ["" if not s.strip() or s.strip().startswith(("//", "import ")) else s
                for s in text.splitlines()]

    original = lines(before)
    replaced = lines(after)
    if len(original) != len(replaced):
        raise ValueError("Script edit changes line numbering")
    edits = {i: new for i, (old, new) in enumerate(zip(original, replaced)) if old != new}
    if not edits:
        raise ValueError("Empty script patch")
    return {"sha256": sha256("\n".join(original).encode()).hexdigest(), "lines": edits}


def quest_text(english, russian, extra):
    result = {"strings": {}, "lists": {}}
    if english.keys() & extra.keys():
        raise ValueError("An added quest key shadows a key from the modpack")
    for key, source in english.items():
        if _is_empty_quest_value(source):
            continue
        value = russian.get(key)
        if type(value) is not type(source) or _is_empty_quest_value(value):
            raise ValueError(f"Missing or invalid quest translation: {key}")
        result["lists" if isinstance(value, list) else "strings"][key] = value
    result["strings"].update(extra)
    return result


def text_changes(before, after, path=()):
    """Store only the positions and keys of localized components, never whole loot tables."""
    if before == after:
        return []
    if isinstance(after, dict) and "translate" in after and "fallback" in after:
        old = {"text": before} if isinstance(before, str) else before
        expected = {**old, "translate": after["translate"], "fallback": old["text"]}
        del expected["text"]
        if after == expected:
            return [{"path": list(path), "key": after["translate"]}]
    if isinstance(before, dict) and isinstance(after, dict) and before.keys() == after.keys():
        return [edit for key in before for edit in text_changes(before[key], after[key], (*path, key))]
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        return [edit for i, item in enumerate(before) for edit in text_changes(item, after[i], (*path, i))]
    raise ValueError(f"Unexpected non-text change at {path}")


def build(mc, output, fixtures=None):
    def write_json(name, data):
        (output / name).write_text(json.dumps(data, ensure_ascii=False, sort_keys=True,
                                              separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")

    output.mkdir(parents=True, exist_ok=True)
    lang = mc / "config/ftbquests/quests/lang/en_us"
    english = {k: v for k, (_, v) in quest_entries(sorted(lang.rglob("*.snbt"))).items()}
    russian = {k: v for k, (_, v) in quest_entries([kube.ROOT / "pack/quests_ru/ru_ru.snbt"]).items()}
    extra = {k: v for k, (_, v) in quest_entries([quests.SOURCE / "bukvar_quests.snbt"]).items()}
    text = quest_text(english, russian, extra)
    if sum(map(len, text.values())) != 9192 + 37:
        raise ValueError("Unexpected ATM10 8.8 quest count")
    hover = quests.hover_keys()
    titles = json.loads((kube.ROOT / "pack/assets/bukvar_quests/lang/ru_ru.json").read_bytes())
    text["captions"] = {name: titles[key] for name, key in hover.items()}
    write_json("quests.json", text)

    data, scripts = {}, {}
    spec = content.inputs()["data"]
    with tempfile.TemporaryDirectory() as work:
        for i, generate in enumerate((lambda root, dest: kube.build(root, kube.LANG, dest), content.build, quests.build)):
            archive = Path(work) / f"{i}.zip"
            generate(mc, archive)
            with ZipFile(archive) as z:
                for name in z.namelist():
                    if not name.startswith("kubejs/"):
                        continue
                    localized = z.read(name)
                    if fixtures is not None:
                        target = fixtures / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(localized)
                    relative = name.removeprefix("kubejs/")
                    if name in (content.TOOLTIPS, "kubejs/client_scripts/bukvar_quest_tooltips.js"):
                        (output / Path(name).name).write_bytes(localized)
                    elif name.endswith(".js"):
                        scripts[relative] = script_patch((mc / name).read_text(encoding="utf-8"),
                                                         localized.decode())
                    else:
                        info = spec.get(relative) or spec[name]
                        if "jar" in info:
                            with ZipFile(mc / "mods" / info["jar"]) as mod:
                                original = mod.read(relative)
                        else:
                            original = (mc / name).read_bytes()
                        changes = text_changes(json.loads(original), json.loads(localized))
                        if len(changes) != info["messages"]:
                            raise ValueError(f"Missing text edits in {relative}")
                        key = relative.removeprefix("data/").replace("/", ":", 1)
                        data[key] = {"sha256": info["sha256"], "changes": changes}
    if len(data) != 24 or len(scripts) != 8:
        raise ValueError("Unexpected ATM10 8.8 overlay count")
    write_json("data.json", data)
    write_json("scripts.json", scripts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, help="Test-only output for comparison with the ZIP build")
    args = parser.parse_args()
    build(kube.REFERENCE, args.out, args.fixtures)

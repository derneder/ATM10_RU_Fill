"""Build localized ATM10 8.8 data and messages without editing the clean reference."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from atm10_kubejs import REFERENCE, ROOT
from bukvar import InputError, language_object, token_checks

SOURCE = ROOT / "localization/atm10-8.8"
LANG = ROOT / "pack/assets/bukvar_content/lang"
TOOLTIPS = "kubejs/client_scripts/bukvar_loot.js"
# These items must still stack with the originals or match a vault's key component.
DISPLAY_ONLY = {"minecraft:trial_key", "minecraft:ominous_trial_key", "minecraft:emerald"}


def inputs():
    path = SOURCE / "content.json"
    return language_object(path.read_bytes(), path)


def messages():
    def read(locale):
        path = LANG / (locale + ".json")
        return language_object(path.read_bytes(), path)

    en, ru = read("en_us"), read("ru_ru")
    if en.keys() != ru.keys():
        raise ValueError(f"Unpaired keys: {sorted(en.keys() ^ ru.keys())}")
    for key, text in en.items():
        if not re.fullmatch(r"[a-z0-9._]+", key):
            raise ValueError(f"Invalid translation key: {key}")
        if not isinstance(text, str) or not text.strip() or not isinstance(ru[key], str):
            raise ValueError(f"Expected a message for {key}")
        if token_checks(text, ru[key], "bukvar_content"):
            raise ValueError(f"Invalid translation: {key}")
    if len(set(en.values())) != len(en):
        raise ValueError("Duplicate English messages")
    return en, ru


def checked(raw, digest, path):
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"{path} differs from the original ATM10 8.8 file")
    return raw


def localize_json(value, keys, used, field=None):
    """Only convert literal text fields in pinned files. Leave style and gameplay data intact."""
    if isinstance(value, list):
        return [localize_json(v, keys, used, field) for v in value]
    if isinstance(value, dict):
        if "translate" in value:
            return value
        if value.get("text") in keys:
            text = value["text"]
            used.append(keys[text])
            return {**{k: v for k, v in value.items() if k != "text"}, "translate": keys[text], "fallback": text}
        return {k: localize_json(v, keys, used, k) for k, v in value.items()}
    if isinstance(value, str) and field in ("minecraft:item_name", "title", "name", "description", "extra_wiki_lines"):
        if value in keys:
            used.append(keys[value])
            return {"translate": keys[value], "fallback": value}
    return value


# Text assembled by the pack from multiple styled components. Preserve the click/hover actions.
FRAGMENTS = {
    'Text.of("Version ").append(Text.green(cfLatestVersion)).append(" is already available!")':
        ("Version %s is already available!", "Text.green(cfLatestVersion)"),
    'Text.of("We are preparing to ").append(Text.red("REMOVE")).append(" mod ").append(Text.blue("Hyperbox"))'
    '.append(", be ready when updating to version 6.0+")':
        ("We are preparing to %s mod %s, be ready when updating to version 6.0+", 'Text.red(@REMOVE@), Text.blue("Hyperbox")'),
    'Text.of("We just launched ").append(Text.green("All The Mons (ATM10 + Cobblemon)")'
    '.clickOpenUrl("https://www.curseforge.com/minecraft/modpacks/all-the-mons")'
    '.hover(Text.translatable("mco.notification.visitUrl.buttonText.default"))).append(" for public beta testing!")':
        ("We just launched %s for public beta testing!",
         'Text.green("All The Mons (ATM10 + Cobblemon)").clickOpenUrl("https://www.curseforge.com/minecraft/modpacks/all-the-mons")'
         '.hover(Text.translatable("mco.notification.visitUrl.buttonText.default"))'),
    '"Removed banned entity: " + event.entity.type + " at " + event.entity.blockPosition().toShortString()':
        ("Removed banned entity: %s at %s", "String(event.entity.type), event.entity.blockPosition().toShortString()"),
    '"Removing banned block entity at " + pos.toShortString()':
        ("Removing banned block entity at %s", "pos.toShortString()"),
}


def localize_script(script, keys, ru, used):
    def component(text, args=""):
        key = keys[text]
        used.append(key)
        tail = ", " + args if args else ""
        return f'Text.translatableWithFallback("{key}", {json.dumps(text)}{tail})'

    def literal(match):
        text = json.loads(match[0])
        key = keys.get(text)
        if not key or not key.startswith("bukvar.notice.") or text in ("server", "is banned on this", "REMOVE"):
            return match[0]
        if key.startswith("bukvar.notice.compat."):
            # KubeJSTweaks accepts a Java String before the client's language is loaded.
            used.append(key)
            return json.dumps(ru[key], ensure_ascii=False)
        return component(text)

    # Replace complete literals in the original simple calls only, never the inserted fallbacks.
    script = re.sub(r'"(?:[^"\\\r\n]|\\.)*"', literal, script)
    for source, (text, args) in FRAGMENTS.items():
        if source in script:
            if "@REMOVE@" in args:
                args = args.replace("@REMOVE@", component("REMOVE"))
            script = script.replace(source, component(text, args))

    sign = ''''"is banned on this"', "server"'''
    if sign in script:
        lines = []
        for text in ("is banned on this", "server"):
            used.append(keys[text])
            lines.append(json.dumps(json.dumps({"translate": keys[text], "fallback": text}, separators=(",", ":"))))
        script = script.replace(sign, ", ".join(lines))

    return script


def loot_names(table, keys, names):
    """Build the client lookup from actual rolls, including notes unique to one structure."""
    only_tooltips = set()
    for pool in table["pools"]:
        for entry in pool["entries"]:
            used = []
            localize_json(entry, keys, used)
            if not used:
                continue
            titles = [key for key in used if key.startswith("bukvar.loot.name.")]
            if len(titles) != 1:
                raise ValueError(f"Expected a single loot name: {used}")
            item = entry["name"]
            title = next(text for text, key in keys.items() if key == titles[0])
            labels = names[item].setdefault(title, {})
            labels.update({text: key for text, key in keys.items() if key in used})
            only_tooltips.add(item in DISPLAY_ONLY)
    if len(only_tooltips) != 1:
        raise ValueError("Unexpected mix of quest keys and ordinary loot")
    return only_tooltips.pop()


def build(mc, output):
    spec = inputs()
    en, ru = messages()
    keys = {text: key for key, text in en.items()}
    files = {}
    seen = set()
    names = defaultdict(dict)
    for group in ("data", "scripts"):
        for path, info in spec[group].items():
            if "jar" in info:
                with ZipFile(mc / "mods" / info["jar"]) as archive:
                    raw = archive.read(path)
                target = "kubejs/" + path
                if (mc / target).exists():
                    raise ValueError(f"Unexpected data override: {target}")
            else:
                target = path
                raw = (mc / path).read_bytes()
            checked(raw, info["sha256"], path)
            used = []
            display_only = False
            if group == "scripts":
                data = localize_script(raw.decode(), keys, ru, used)
            else:
                source = language_object(raw, path)
                if "/loot_table/" in path:
                    display_only = loot_names(source, keys, names)
                data = json.dumps(localize_json(source, keys, used), ensure_ascii=False, indent=2) + "\n"
            if len(used) != info["messages"]:
                raise ValueError(f"{path}: expected {info['messages']} messages, got {len(used)}")
            seen.update(used)
            if not display_only:
                files[target] = data.encode()

    expected = {key for key in en if key.startswith("bukvar.") and not key.startswith("bukvar.guide.")}
    if expected != seen:
        raise ValueError(f"Unexpected or unused keys: {sorted(seen ^ expected)}")
    if (mc / TOOLTIPS).exists():
        raise ValueError(f"Expected a clean reference without {TOOLTIPS}")
    table = "const bukvarLootNames = " + json.dumps(names, ensure_ascii=False, indent=2) + "\n\n"
    files[TOOLTIPS] = table.encode() + (SOURCE / "bukvar_loot.js").read_bytes()
    with ZipFile(output, "x") as archive:
        for name, raw in sorted(files.items()):
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, raw, compress_type=ZIP_DEFLATED)
    return len(files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New content ZIP")
    args = parser.parse_args()
    try:
        count = build(REFERENCE, args.out)
    except (OSError, ValueError, InputError) as exc:
        parser.error(str(exc))
    print(f"Created {args.out} with {count} localized files")

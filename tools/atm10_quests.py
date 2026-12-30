"""Build the client tooltip and quest text overrides for an unmodified ATM10 8.8."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from atm10_kubejs import REFERENCE, ROOT
from bukvar import InputError, language_object, token_checks

CHAPTERS = Path("config/ftbquests/quests/chapters")
SOURCE = ROOT / "localization/atm10-8.8"
ADDITIONS = {
    "config/ftbquests/quests/lang/ru_ru/bukvar_quests.snbt": SOURCE / "bukvar_quests.snbt",
    "kubejs/client_scripts/bukvar_quest_tooltips.js": SOURCE / "bukvar_quest_tooltips.js",
}

# Version-specific chapter fingerprints and the number of unkeyed legacy captions.
IMAGES = {
    "apotheosis_gear": ("f90e9a99116e1ec0f50464b30f3e6f9a4345eba33942a01fa878c7db89fcee7c", 1),
    "bumblezone": ("006616207f6ddc32cf7dae62e348d1ed666e81c00f660f3f18dba3dd537ca61c", 4),
    "extended__advanced_ae": ("c85eb872124a31f9e12d8a2b01f3baddc5380df301def75cdd3a0c23af413a69", 4),
    "industrial_foregoing": ("7041f9a0fa857ed913b5f835bd90c92104d9ed2bdb0219ab4ae8bb7edfe58dfb", 6),
    "justdirethings": ("aa10053de57e44544528ad738c1c60b0b0dae73bf907d6ac9ed6b235108163ed", 1),
    "productive_trees": ("65f59542c108c7084615e9ecd139f94789396a297fb9592de86ea4742a5e2042", 1),
    "railcraft": ("4b5376b4caf6595b7ff965c02783249af673dcca029649ae80cb5137753aedca", 21),
    "welcome": ("1559180304a2339cf50d4751cbbfbe863ef3075e55a57fa538557153750fcde9", 1),
}
HOVER = re.compile(r'^([ \t]*hover: \[)("(?:[^"\\\r\n]|\\.)*")(?=\][ \t]*\r?$)', re.MULTILINE)


def hover_keys():
    def read(locale):
        path = ROOT / f"pack/assets/bukvar_quests/lang/{locale}.json"
        return language_object(path.read_bytes(), path)

    en, ru = read("en_us"), read("ru_ru")
    if en.keys() != ru.keys():
        raise ValueError(f"Unpaired quest translations: {sorted(en.keys() ^ ru.keys())}")
    result = {}
    for key, text in en.items():
        if not re.fullmatch(r"bukvar\.quests\.(hover|item|lore)\.[a-z0-9_]+", key):
            raise ValueError(f"Invalid translation key: {key}")
        if not isinstance(text, str) or not text.strip() or not isinstance(ru[key], str):
            raise ValueError(f"Expected a message for {key}")
        if token_checks(text, ru[key], "bukvar_quests"):
            raise ValueError(f"Invalid quest translation: {key}")
        if key.startswith("bukvar.quests.hover."):
            if text in result:
                raise ValueError(f"Duplicate image text: {text}")
            result[text] = key
    return result


def localize(source, keys):
    """FTB reads a string from SNBT, then parses its contents as a chat component."""
    used = []

    def replace(match):
        caption = json.loads(match[2])
        if caption not in keys:
            raise ValueError(f"Unknown image caption: {caption}")
        key = keys[caption]
        used.append(key)
        component = json.dumps({"translate": key, "fallback": caption}, separators=(",", ":"))
        return match[1] + json.dumps(component)

    return HOVER.sub(replace, source), used


def build(mc, output):
    keys = hover_keys()
    used = set()
    files = {}
    for name, (digest, expected) in IMAGES.items():
        path = CHAPTERS / (name + ".snbt")
        raw = (mc / path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"{path} differs from the original ATM10 8.8 chapter")
        result, found = localize(raw.decode("utf-8"), keys)
        if len(found) != expected:
            raise ValueError(f"{path}: expected {expected} captions, got {len(found)}")
        used.update(found)
        files[path.as_posix()] = result.encode("utf-8")
    if used != set(keys.values()):
        raise ValueError(f"Unused image translations: {sorted(set(keys.values()) - used)}")
    for name, source in ADDITIONS.items():
        if (mc / name).exists():
            raise ValueError(f"Expected a clean reference without {name}")
        files[name] = source.read_bytes()

    with ZipFile(output, "x") as archive:
        for name, raw in files.items():
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, raw, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New quest overlay ZIP")
    args = parser.parse_args()
    try:
        build(REFERENCE, args.out)
    except (OSError, ValueError, InputError) as exc:
        parser.error(str(exc))
    print(f"Created {args.out} with {len(IMAGES)} chapters and {len(ADDITIONS)} new files")

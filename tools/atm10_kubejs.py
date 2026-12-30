"""Build the four localized KubeJS overrides from a clean ATM10 8.8 client."""
import argparse
import ast
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from bukvar import InputError, language_object, token_checks

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "dist/atm10/8.8/minecraft"
LANG = ROOT / "pack/assets/bukvar/lang"

# SHA-256 of each original override and number of translatable occurrences.
SCRIPTS = {
    "client_scripts/tooltips.js": ("947c8ce598661a83748354b586df41ee11b3ad0bbe60ec7dc4cd01117dcee686", 63),
    "client_scripts/Mekanism-Tooltips.js": ("a84d3abc2c9ee0c72c09145f9ea3e8cd709d87afa9e12872dc11d68bd3e1c716", 24),
    "client_scripts/RecipeViewer.js": ("07a4a2da9899f0c9f8d4361dec095549e169444025bb7ca9ea631a2fedc29861", 5),
    "startup_scripts/CustomAdditions.js": ("7034deb185bac00794a97c17072debc3d6aa6ebb5177d771108db8b06d385ba3", 1),
}

# The pinned scripts put each tooltip or recipe text on its own line.
MESSAGE = re.compile(
    r"^(?P<indent>[ \t]*)(?P<call>Text\.(?:of|red|green)\(|player\.statusMessage = )?"
    r"""(?P<literal>"(?:[^"\\\r\n]|\\.)*"|'(?:[^'\\\r\n]|\\.)*')(?P<end>\)?)(?=,?\r?$)""",
    re.MULTILINE,
)


def localize(script, by_text):
    used = []

    def replace(match):
        literal = match["literal"]
        key = by_text.get(ast.literal_eval(literal))
        if key is None:
            return match[0]
        used.append(key)
        component = f'Text.translatableWithFallback("{key}", {literal})'
        if match["call"] == "Text.of(":
            return match["indent"] + component
        return match["indent"] + (match["call"] or "") + component + match["end"]

    return MESSAGE.sub(replace, script), used


def translations(folder):
    def read(locale):
        path = folder / f"{locale}.json"
        return language_object(path.read_bytes(), path)

    en, ru = read("en_us"), read("ru_ru")
    if en.keys() != ru.keys():
        raise ValueError(f"Unpaired script translations: {sorted(en.keys() ^ ru.keys())}")
    by_text = {}
    for key, text in en.items():
        if not re.fullmatch(r"bukvar\.atm10\.[a-z0-9_.]+", key):
            raise ValueError(f"Invalid translation key: {key}")
        if not isinstance(text, str) or not text.strip() or not isinstance(ru[key], str):
            raise ValueError(f"Expected a message for {key}")
        if text in by_text:
            raise ValueError(f"Duplicate script text for {key} and {by_text[text]}")
        issues = token_checks(text, ru[key], "bukvar")
        if issues:
            raise ValueError(f"Invalid translation for {key}: {issues}")
        by_text[text] = key
    return by_text


def build(mc, lang, output):
    by_text = translations(lang)
    used = set()
    scripts = {}
    for name, (digest, expected) in SCRIPTS.items():
        path = Path("kubejs") / name
        raw = (mc / path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"{path} differs from the original ATM10 8.8 script")
        script, keys = localize(raw.decode("utf-8"), by_text)
        if len(keys) != expected:
            raise ValueError(f"{path}: expected {expected} messages, got {len(keys)}")
        used.update(keys)
        scripts[path.as_posix()] = script.encode("utf-8")
    unused = set(by_text.values()) - used
    if unused:
        raise ValueError(f"Unused script keys: {sorted(unused)}")

    with ZipFile(output, "x") as archive:
        for name, data in scripts.items():
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New scripts-only ZIP")
    args = parser.parse_args()
    try:
        build(REFERENCE, LANG, args.out)
    except (OSError, ValueError, InputError) as exc:
        parser.error(str(exc))
    print(f"Created {args.out} with {len(SCRIPTS)} KubeJS scripts")

"""Measure language key and book file coverage on a verified ATM10 reference tree."""
import argparse
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from atm10 import BASE, sync, target, version_number

LANG = re.compile(r"assets/([a-z0-9_.-]+)/lang/(en_us|ru_ru)\.json")
PACK = Path(__file__).resolve().parents[1] / "pack"


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def group(entries):
    groups = defaultdict(dict)
    for (namespace, key), value in entries.items():
        groups[namespace][key] = value
    return groups


class Catalog:
    """Keep (namespace, key) distinct. Report ambiguous inputs before flattening them."""

    def __init__(self):
        self.en = {}
        self.ru = {}
        self.jar_en = set()
        self.sources = {}
        self.issues = []

    def add(self, source, name, raw):
        namespace, locale = LANG.fullmatch(name).groups()
        if namespace in (".", ".."):
            raise ValueError(f"Bad namespace in {name}")
        location = f"{source}/{name}"

        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    self.issues.append({"issue": "duplicate", "file": location, "key": key,
                                        "different": value != result[key]})
                result[key] = value
            return result

        try:
            values = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs)
            if not isinstance(values, dict):
                raise ValueError("Expected a JSON object")
        except ValueError as exc:
            self.issues.append({"issue": "invalid_json", "file": location, "error": str(exc)})
            if locale == "en_us" or source == "pack":
                raise
            return

        jar = source.endswith(".jar")
        table = self.en if locale == "en_us" else self.ru
        for key, value in values.items():
            ident = (namespace, key)
            if jar and ident in table and value != table[ident]:
                self.issues.append({"issue": "conflict", "file": location, "key": key,
                                    "previous": self.sources[locale, ident]})
            if jar and locale == "en_us":
                self.jar_en.add(ident)
            self.sources[locale, ident] = source
            table[ident] = value

    def write(self, out):
        uncovered = self.en.keys() - self.ru.keys()
        missing = group({k: self.en[k] for k in uncovered})
        # A key may already be supplied by a different namespace. Keep these
        # candidates in the namespace-based totals and flag them for review.
        names = {key for ns, key in uncovered}
        alternatives = defaultdict(dict)
        for (ns, key), text in self.ru.items():
            if key in names:
                alternatives[key][ns] = text
        other = group({k: alternatives[k[1]] for k in uncovered if k[1] in alternatives})
        (out / "other_namespaces.json").write_text(dump(other), encoding="utf-8")
        (out / "missing.json").write_text(dump(missing), encoding="utf-8")
        (out / "input_issues.json").write_text(dump(self.issues), encoding="utf-8")
        # Plan against the actual Bukvar pack. Exclude native or KubeJS-only
        # translations so applying jobs never copies their entire merged tree.
        work = {k: v for k, v in self.en.items()
                if k in uncovered or self.sources["ru_ru", k] == "pack"}
        for stem, locale, entries in [("en_us", "en_us", self.en), ("ru_ru", "ru_ru", self.ru),
                                      ("pack_en", "en_us", work)]:
            with zipfile.ZipFile(out / f"{stem}.zip", "w", zipfile.ZIP_DEFLATED) as z:
                for ns, mapping in sorted(group(entries).items()):
                    z.writestr(f"assets/{ns}/lang/{locale}.json", dump(mapping))
        return {
            "jar_keys": len(self.jar_en), "jar_missing": len(self.jar_en - self.ru.keys()),
            "kubejs_only_keys": len(self.en) - len(self.jar_en), "total": len(self.en),
            "missing": len(uncovered), "other_namespace_hits": sum(map(len, other.values())),
            "missing_by_namespace": {ns: len(items) for ns, items in missing.items()},
            "issues": Counter(x["issue"] for x in self.issues),
        }


def book(name):
    match = re.fullmatch(r"(?:assets|data)/([^/]+/patchouli_books/[^/]+)/(en_us|ru_ru)/(.+\.json)", name)
    if match:
        prefix, locale, path = match.groups()
        return "patchouli", f"{prefix}/{path}", locale
    match = re.fullmatch(r"assets/([^/]+)/ae2guide/(_ru_ru/)?([^_].*\.md)", name)
    if match:
        ns, translated, path = match.groups()
        return "guideme", f"{ns}/{path}", "ru_ru" if translated else "en_us"
    return None


def quest_keys(paths):
    # FTB's exported flat language maps use one unquoted key at the start of a line.
    result = {}
    for path in paths:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip().startswith(('"', ']', '{', '}', '//', '#')) or not line.strip():
                continue
            match = re.match(r'^\s*([\w.\-]+)\s*:', line)
            if not match or match[1] in result:
                raise ValueError(f"Unexpected or duplicate entry in {path.name}: {line[:64]}")
            result[match[1]] = path.name
    return result


def quests(mc, out):
    lang = mc / "config/ftbquests/quests/lang"
    en = quest_keys(sorted((lang / "en_us").rglob("*.snbt")))
    if not en:
        raise ValueError(f"Missing split English quests under {lang}")
    native = quest_keys(sorted((lang / "ru_ru").rglob("*.snbt")))
    ru = quest_keys([PACK / "quests_ru/ru_ru.snbt"])
    missing = en.keys() - ru.keys()
    details = {"missing": {key: en[key] for key in missing}, "pack_only": sorted(ru.keys() - en.keys())}
    (out / "quests.json").write_text(dump(details), encoding="utf-8")
    return {"en": len(en), "pack": len(ru), "missing": len(missing),
            "missing_after_native": len(missing - native.keys()), "pack_only": len(details["pack_only"]),
            "types": Counter(k.split(".")[0] for k in missing),
            "quest_chapters": Counter(en[k] for k in missing if k.startswith("quest."))}


def audit(mc, out):
    out.mkdir(exist_ok=True)
    lang = Catalog()
    books = defaultdict(set)

    def visit(source, name, read):
        if LANG.fullmatch(name):
            lang.add(source, name, read())
        elif "patchouli_books/" in name or "ae2guide/" in name:
            item = book(name)
            if item:
                kind, path, locale = item
                books[kind, locale].add(path)

    for path in sorted((mc / "mods").glob("*.jar")):
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if "/lang/" in info.filename or "/patchouli_books/" in info.filename or "/ae2guide/" in info.filename:
                    visit(path.name, info.filename, lambda: z.read(info))
    for root in (mc / "kubejs", PACK):
        for path in sorted((root / "assets").rglob("*")):
            if path.is_file():
                visit(root.name, path.relative_to(root).as_posix(), path.read_bytes)

    result = {"lang": lang.write(out), "quests": quests(mc, out)}
    for kind in ("patchouli", "guideme"):
        en, ru = books[kind, "en_us"], books[kind, "ru_ru"]
        result[kind] = {"english": len(en), "missing_files": sorted(en - ru), "ru_only": sorted(ru - en)}
    (out / "summary.json").write_text(dump(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=version_number, default="8.8")
    args = parser.parse_args()
    root = target(BASE, args.version)
    installed = json.loads((root / "instance.json").read_bytes())
    sync(root, args.version, installed["fileID"], workers=5, offline=True)
    report = audit(root / "minecraft", root / "audit")
    print(f"ATM10 {args.version}: {report['lang']['missing']} language keys and "
          f"{report['quests']['missing']} quest language keys missing. See {root / 'audit/summary.json'}")

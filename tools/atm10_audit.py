"""Measure language key, book file and quest coverage on a verified ATM10 reference tree."""
import argparse
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from atm10 import BASE, sync, target, version_number

LANG = re.compile(r"assets/([a-z0-9_.-]+)/lang/(en_us|ru_ru)\.json")
PACK = Path(__file__).resolve().parents[1] / "pack"
BOOK_KINDS = ("patchouli", "guideme", "ie_manual", "oracle_index", "bestiary")
BOOK_MARKERS = (
    "/patchouli_books/", "/ae2guide/", "/guides/",
    "/manual/", "/oracle_index/books/", "/lang/bestiary/",
)
PRERELEASE = {
    "snapshot": -5, "alpha": -4, "a": -4, "beta": -3, "b": -3,
    "milestone": -2, "m": -2, "rc": -1, "cr": -1,
}
SNBT_STR = re.compile(r'"(?:\\.|[^"\\])*"')
SNBT_KEY = re.compile(r'^(?:"([^"]+)"|([\w.\-]+))\s*:\s*(.*)$')


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def group(entries):
    groups = defaultdict(dict)
    for (namespace, key), value in entries.items():
        groups[namespace][key] = value
    return groups


def version_key(raw):
    """Order Maven/NeoForge artifact versions without mixing int and str comparisons."""
    main, _, build = raw.partition("+")
    core, dash, qual = main.partition("-")
    core_key = tuple(
        (1, int(part)) if part.isdigit() else (0, part.casefold())
        for part in re.findall(r"[0-9]+|[A-Za-z]+", core)
    )
    if not dash:
        qual_key = ((2, 0, ""),)
    else:
        tokens = re.findall(r"[0-9]+|[A-Za-z]+", qual)
        parts = []
        for idx, tok in enumerate(tokens):
            low = tok.casefold()
            if idx == 0 and low in PRERELEASE:
                parts.append((0, PRERELEASE[low], low))
            elif idx == 0 and tok.isdigit():
                parts.append((3, int(tok), ""))
            elif tok.isdigit():
                parts.append((1, int(tok), ""))
            else:
                parts.append((0, PRERELEASE.get(low, 0), low))
        qual_key = tuple(parts) or ((1, 0, ""),)
    return (core_key, qual_key, build.casefold())


def resolve_jarjar(mod_paths):
    """Resolve NeoForge META-INF/jarjar/metadata.json recursively, keeping the highest version."""
    candidates = {}
    scanned = set()

    def collect(zf, label):
        if "META-INF/jarjar/metadata.json" not in zf.namelist():
            return
        meta = json.loads(zf.read("META-INF/jarjar/metadata.json").decode("utf-8-sig"))
        names = set(zf.namelist())
        for entry in meta.get("jars", []):
            ident = entry.get("identifier") or {}
            ga = (ident.get("group", ""), ident.get("artifact", ""))
            ver = (entry.get("version") or {}).get("artifactVersion", "")
            inner_path = entry.get("path", "")
            if not inner_path or inner_path not in names:
                continue
            inner_label = f"{label}!{inner_path}"
            rank = (version_key(ver), inner_label)
            current = candidates.get(ga)
            if current is None or rank > current[0]:
                candidates[ga] = (rank, inner_label, zf.read(inner_path))

    for path in mod_paths:
        with zipfile.ZipFile(path) as z:
            collect(z, path.name)

    while True:
        pending = [
            (ga, label, raw)
            for ga, (_, label, raw) in sorted(candidates.items())
            if (ga, label) not in scanned
        ]
        if not pending:
            break
        for ga, label, raw in pending:
            scanned.add((ga, label))
            with zipfile.ZipFile(io.BytesIO(raw)) as inner:
                collect(inner, label)

    return sorted(((label, raw) for _, label, raw in candidates.values()), key=lambda x: x[0])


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

    def write(self, out, jarjar_loaded=0):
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
            "jarjar_loaded": jarjar_loaded,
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
    match = re.fullmatch(r"assets/([^/]+/guides/[^/]+/[^/]+)/(_ru_ru/)?([^_].*\.md)", name)
    if match:
        prefix, translated, path = match.groups()
        return "guideme", f"{prefix}/{path}", "ru_ru" if translated else "en_us"
    match = re.fullmatch(r"assets/([^/]+)/manual/(en_us|ru_ru)/(.+\.txt)", name)
    if match:
        ns, locale, path = match.groups()
        return "ie_manual", f"{ns}/{path}", locale
    match = re.fullmatch(r"assets/oracle_index/books/([^/]+)/translated/([^/]+)/(.+\.mdx?)", name)
    if match:
        book_id, locale, path = match.groups()
        return ("oracle_index", f"{book_id}/{path}", "ru_ru") if locale == "ru_ru" else None
    match = re.fullmatch(r"assets/oracle_index/books/([^/]+)/(.+\.mdx?)", name)
    if match and not match.group(2).startswith("translated/"):
        book_id, path = match.groups()
        return "oracle_index", f"{book_id}/{path}", "en_us"
    match = re.fullmatch(r"assets/([^/]+)/lang/bestiary/(en_us|ru_ru)_0/(.+\.txt)", name)
    if match:
        ns, locale, path = match.groups()
        return "bestiary", f"{ns}/{path}", locale
    return None


def _parse_snbt_value(text, filename):
    text = text.strip()
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        items = SNBT_STR.findall(inner)
        if SNBT_STR.sub("", inner).replace(",", "").strip():
            raise ValueError(f"Unexpected array syntax in {filename}: {text[:64]}")
        return [item[1:-1] for item in items]
    if SNBT_STR.fullmatch(text):
        return text[1:-1]
    raise ValueError(f"Unexpected value in {filename}: {text[:64]}")


def quest_entries(paths):
    """Parse FTB Quests flat SNBT language maps, preserving filenames and typed values."""
    result = {}
    for path in paths:
        cur_key = None
        cur_items = None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            s = line.strip()
            if not s or s.startswith(("//", "#")):
                continue
            if cur_key is not None:
                if s == "]":
                    result[cur_key] = (path.name, cur_items)
                    cur_key = cur_items = None
                    continue
                item = s.rstrip(",")
                if not SNBT_STR.fullmatch(item):
                    raise ValueError(f"Unexpected array entry in {path.name}: {line[:64]}")
                cur_items.append(item[1:-1])
                continue
            if s in ("{", "}"):
                continue
            match = SNBT_KEY.match(s)
            if not match:
                raise ValueError(f"Unexpected entry in {path.name}: {line[:64]}")
            key = match.group(1) or match.group(2)
            if key in result:
                raise ValueError(f"Duplicate entry in {path.name}: {line[:64]}")
            val = match.group(3).strip()
            if val == "[":
                cur_key = key
                cur_items = []
            else:
                result[key] = (path.name, _parse_snbt_value(val, path.name))
        if cur_key is not None:
            raise ValueError(f"Unclosed array for {cur_key} in {path.name}")
    return result


def quest_keys(paths):
    return {key: filename for key, (filename, _) in quest_entries(paths).items()}


def _is_empty_quest_value(value):
    return value == "" or (isinstance(value, list) and all(not item for item in value))


def quests(mc, out, pack=PACK):
    lang = mc / "config/ftbquests/quests/lang"
    en = quest_entries(sorted((lang / "en_us").rglob("*.snbt")))
    if not en:
        raise ValueError(f"Missing split English quests under {lang}")
    native = quest_entries(sorted((lang / "ru_ru").rglob("*.snbt")))
    ru = quest_entries([pack / "quests_ru/ru_ru.snbt"])
    missing = en.keys() - ru.keys()
    empty_en = {key for key, (_, val) in en.items() if _is_empty_quest_value(val)}
    shared = sorted(en.keys() & ru.keys())
    type_mismatches = [key for key in shared if type(en[key][1]) is not type(ru[key][1])]
    list_length_mismatches = {
        key: {"en": len(en[key][1]), "ru": len(ru[key][1])}
        for key in shared
        if isinstance(en[key][1], list) and isinstance(ru[key][1], list)
        and len(en[key][1]) != len(ru[key][1])
    }
    details = {
        "missing": {key: en[key][0] for key in missing},
        "empty_en_missing": sorted(missing & empty_en),
        "pack_only": sorted(ru.keys() - en.keys()),
        "type_mismatches": type_mismatches,
        "list_length_mismatches": list_length_mismatches,
    }
    (out / "quests.json").write_text(dump(details), encoding="utf-8")
    return {
        "en": len(en), "pack": len(ru), "missing": len(missing),
        "empty_en": len(empty_en), "empty_en_missing": len(missing & empty_en),
        "missing_after_native": len(missing - native.keys()), "pack_only": len(details["pack_only"]),
        "type_mismatches": len(type_mismatches), "list_length_mismatches": len(list_length_mismatches),
        "types": Counter(k.split(".")[0] for k in missing),
        "quest_chapters": Counter(en[k][0] for k in missing if k.startswith("quest.")),
    }


def audit(mc, out, pack=PACK):
    out.mkdir(exist_ok=True)
    lang = Catalog()
    books = defaultdict(set)

    def visit(source, name, read):
        if LANG.fullmatch(name):
            lang.add(source, name, read())
        elif any(marker in name for marker in BOOK_MARKERS):
            item = book(name)
            if item:
                kind, path, locale = item
                books[kind, locale].add(path)

    def scan_zip(source, zf):
        for info in zf.infolist():
            name = info.filename
            if "/lang/" in name or any(marker in name for marker in BOOK_MARKERS):
                visit(source, name, lambda i=info: zf.read(i))

    mod_paths = sorted((mc / "mods").glob("*.jar"))
    for path in mod_paths:
        with zipfile.ZipFile(path) as z:
            scan_zip(path.name, z)
    nested = resolve_jarjar(mod_paths)
    for label, raw in nested:
        with zipfile.ZipFile(io.BytesIO(raw)) as inner:
            scan_zip(label, inner)

    for root in (mc / "kubejs", pack):
        for sub in ("assets", "data"):
            folder = root / sub
            if not folder.is_dir():
                continue
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    visit(root.name, path.relative_to(root).as_posix(), path.read_bytes)

    result = {"lang": lang.write(out, jarjar_loaded=len(nested)), "quests": quests(mc, out, pack=pack)}
    for kind in BOOK_KINDS:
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

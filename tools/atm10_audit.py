"""Measure language key, book file and quest coverage on a verified ATM10 reference tree."""
import argparse
import hashlib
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
    "/manual/", "/oracle_index/books/", "/lang/bestiary/", "/herbsandharvest/books/",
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


def write_snapshot(path, entries, locale="en_us"):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for ns, mapping in sorted(group(entries).items()):
            z.writestr(f"assets/{ns}/lang/{locale}.json", dump(mapping))


def english_snapshot(path):
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            match = LANG.fullmatch(name)
            if match and match[2] == "en_us":
                for key, value in json.loads(archive.read(name)).items():
                    yield (match[1], key), value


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


def _nested(zf, parent):
    """Only load dependencies declared by the containing archive."""
    names = set(zf.namelist())
    if "META-INF/jarjar/metadata.json" in names:
        metadata = json.loads(zf.read("META-INF/jarjar/metadata.json"))
        for entry in metadata["jars"]:
            ident = entry["identifier"]
            name = entry["path"]
            if not name or name not in names:
                raise ValueError(f"{parent}: missing Jar-in-Jar dependency {name!r}")
            yield ((ident["group"], ident["artifact"]), entry["version"]["artifactVersion"],
                   f"{parent}!{name}", zf.read(name))
    elif "fabric.mod.json" in names and any(n.startswith("META-INF/jars/") for n in names):
        for entry in json.loads(zf.read("fabric.mod.json")).get("jars", []):
            name = entry["file"]
            raw = zf.read(name)
            with zipfile.ZipFile(io.BytesIO(raw)) as child:
                meta = json.loads(child.read("fabric.mod.json"))
            yield (("fabric", meta["id"]), meta["version"], f"{parent}!{name}", raw)


def resolve_jarjar(mod_paths):
    """Select the highest declared version, pruning children of displaced dependencies."""
    def add(candidates, entries):
        for identity, version, label, raw in entries:
            rank = version_key(version), label
            if identity not in candidates or rank > candidates[identity][0]:
                candidates[identity] = (rank, label, raw)

    direct = {}
    for path in mod_paths:
        with zipfile.ZipFile(path) as z:
            add(direct, _nested(z, path.name))

    # Rebuild from the roots each round, retaining cached reads of winning files.
    selected = direct
    children = {}
    seen = set()
    while True:
        state = frozenset(label for _, label, _ in selected.values())
        if state in seen:
            raise ValueError("Nested archive versions do not converge")
        seen.add(state)
        following = direct.copy()
        for _, label, raw in selected.values():
            if label not in children:
                with zipfile.ZipFile(io.BytesIO(raw)) as inner:
                    children[label] = list(_nested(inner, label))
            add(following, children[label])
        if following == selected:
            return sorted((label, raw) for _, label, raw in selected.values())
        selected = following


class Catalog:
    """Keep (namespace, key) distinct. Report ambiguous inputs before flattening them."""

    def __init__(self):
        self.en = {}
        self.ru = {}
        self.jar_en = set()
        self.kubejs_en = set()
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
            if source == "kubejs" and locale == "en_us":
                self.kubejs_en.add(ident)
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
        write_snapshot(out / "en_us.zip", self.en)
        write_snapshot(out / "ru_ru.zip", self.ru, "ru_ru")
        write_snapshot(out / "pack_en.zip", work)
        return {
            "jar_keys": len(self.jar_en), "jar_missing": len(self.jar_en - self.ru.keys()),
            "jarjar_loaded": jarjar_loaded,
            "kubejs_only_keys": len(self.kubejs_en - self.jar_en),
            "pack_only_keys": len(self.en.keys() - self.jar_en - self.kubejs_en),
            "total": len(self.en),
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
    # Legacy books such as MFFS use .translated, schema 1 uses translated.
    match = re.fullmatch(r"assets/oracle_index/books/([^/]+)/\.?translated/([^/]+)/(.+\.mdx?)", name)
    if match:
        book_id, locale, path = match.groups()
        return ("oracle_index", f"{book_id}/{path}", "ru_ru") if locale == "ru_ru" else None
    match = re.fullmatch(r"assets/oracle_index/books/([^/]+)/(.+\.mdx?)", name)
    if match and not match.group(2).startswith(("translated/", ".translated/")):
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
        if not re.fullmatch(rf"{SNBT_STR.pattern}(?:\s*,\s*{SNBT_STR.pattern})*\s*,?", inner):
            raise ValueError(f"Unexpected array syntax in {filename}: {text[:64]}")
        return [json.loads(item) for item in SNBT_STR.findall(inner)]
    if SNBT_STR.fullmatch(text):
        return json.loads(text)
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
            s = s.removesuffix(",").rstrip()
            if cur_key is not None:
                if s == "]":
                    result[cur_key] = (path.name, cur_items)
                    cur_key = cur_items = None
                    continue
                if not SNBT_STR.fullmatch(s):
                    raise ValueError(f"Unexpected array entry in {path.name}: {line[:64]}")
                cur_items.append(json.loads(s))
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
    return not value.strip() if isinstance(value, str) else all(not item.strip() for item in value)


def quests(mc, out, pack=PACK, *, sources=None):
    lang = mc / "config/ftbquests/quests/lang"
    en = quest_entries(sorted((lang / "en_us").rglob("*.snbt")))
    if not en:
        raise ValueError(f"Missing split English quests under {lang}")
    if sources is not None:
        sources["quests"] = {key: fingerprint(value) for key, (_, value) in en.items()}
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
        "empty_ru": [key for key in shared if key not in empty_en and _is_empty_quest_value(ru[key][1])],
        "same_as_en": [key for key in shared if key not in empty_en and en[key][1] == ru[key][1]],
        "pack_only": sorted(ru.keys() - en.keys()),
        "type_mismatches": type_mismatches,
        "list_length_mismatches": list_length_mismatches,
    }
    (out / "quests.json").write_text(dump(details), encoding="utf-8")
    return {
        "en": len(en), "pack": len(ru), "missing": len(missing),
        "empty_en": len(empty_en), "empty_en_missing": len(missing & empty_en),
        "empty_ru": len(details["empty_ru"]), "same_as_en": len(details["same_as_en"]),
        "missing_nonempty": len(missing - empty_en),
        "missing_after_native": len(missing - native.keys()), "pack_only": len(details["pack_only"]),
        "type_mismatches": len(type_mismatches), "list_length_mismatches": len(list_length_mismatches),
        "types": Counter(k.split(".")[0] for k in missing),
        "quest_chapters": Counter(en[k][0] for k in missing if k.startswith("quest.")),
    }


def fingerprint(value):
    return hashlib.sha256(dump(value).encode("utf-8")).hexdigest()


def book_fingerprint(raw, name):
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").strip()
    if name.endswith(".json"):
        try:
            return fingerprint(json.loads(text))
        except ValueError:
            pass  # Some books allow comments. Compare those files as text.
    return fingerprint(text)


def inline_fields(value, path=""):
    """Herbs & Harvest combines language keys and visible text in one unlocalized tree."""
    if isinstance(value, dict):
        for key, child in value.items():
            field = f"{path}.{key}" if path else key
            text_key = key == "text" and value.get("type") == "text" and not value.get("literal_text")
            if (text_key or key in {"literal_text", "summary"}) and isinstance(child, str) and child.strip():
                yield field, child
            else:
                yield from inline_fields(child, field)
    if isinstance(value, list):
        for index, child in enumerate(value):
            yield from inline_fields(child, f"{path}[{index}]")


def inline_book(raw):
    text = raw.decode("utf-8-sig").strip()
    try:
        value, end = json.JSONDecoder().raw_decode(text)
    except ValueError as exc:
        return {"fields": {}, "error": str(exc)}
    result = {"fields": {}, "references": {}}
    for field, content in inline_fields(value):
        is_key = re.fullmatch(r"[a-z0-9_-]+(?:\.[a-z0-9_-]+){2,}", content)
        result["references" if is_key else "fields"][field] = content
    if text[end:].strip():
        result["error"] = "Extra data after the first JSON object"
    return result


def compare_entries(old, new):
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed_en": sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
    }


def changes_since(baseline, previous, sources, current, out):
    """Compare English inputs, independent of the installed Russian overlays."""
    report = {kind: compare_entries(previous[kind], entries) for kind, entries in sources.items()}
    old = dict(english_snapshot(baseline / "en_us.zip"))
    # A formerly native translation can disappear between releases. Use the
    # full baseline for today's workload, plus genuinely removed pack entries.
    scope = {k for k, _ in english_snapshot(out / "pack_en.zip")}
    scope.update(k for k, _ in english_snapshot(baseline / "pack_en.zip") if k not in current)
    write_snapshot(out / "baseline_pack_en.zip", {k: old[k] for k in scope & old.keys()})
    report["lang"] = {}
    for change, entries in compare_entries(old, current).items():
        by_namespace = defaultdict(list)
        for ns, key in entries:
            by_namespace[ns].append(key)
        report["lang"][change] = dict(by_namespace)
    return report


def audit(mc, out, pack=PACK, *, baseline=None):
    if baseline is not None:
        if baseline.resolve() == out.resolve():
            raise ValueError("The baseline and output directories must differ")
        previous = json.loads((baseline / "sources.json").read_bytes())
    out.mkdir(parents=True, exist_ok=True)
    lang = Catalog()
    books = defaultdict(dict)
    inline = {}
    inline_sources = {}

    def visit(source, name, read):
        if LANG.fullmatch(name):
            lang.add(source, name, read())
        elif name.startswith("assets/herbsandharvest/books/") and name.endswith(".json"):
            inline[name] = inline_book(read())
            if source != "pack":
                inline_sources[name] = fingerprint(inline[name])
        elif any(marker in name for marker in BOOK_MARKERS):
            item = book(name)
            if item:
                kind, path, locale = item
                books[kind, locale][path] = book_fingerprint(read(), name)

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

    for source, root in (("kubejs", mc / "kubejs"), ("pack", pack)):
        for sub in ("assets", "data"):
            folder = root / sub
            if not folder.is_dir():
                continue
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    visit(source, path.relative_to(root).as_posix(), path.read_bytes)

    sources = {}
    result = {"lang": lang.write(out, jarjar_loaded=len(nested)),
              "quests": quests(mc, out, pack=pack, sources=sources)}
    for kind in BOOK_KINDS:
        en, ru = books[kind, "en_us"], books[kind, "ru_ru"]
        sources[kind] = en
        result[kind] = {
            "english": len(en), "missing_files": sorted(en.keys() - ru.keys()),
            "ru_only": sorted(ru.keys() - en.keys()),
            "same_as_en": sorted(k for k in en.keys() & ru.keys() if en[k] == ru[k]),
        }
    sources["inline_books"] = inline_sources
    result["inline_books"] = {"files": len(inline), "text_fields": sum(len(i["fields"]) for i in inline.values()),
                              "invalid_json": sorted(name for name, item in inline.items() if "error" in item)}
    (out / "inline_books.json").write_text(dump(inline), encoding="utf-8")
    (out / "sources.json").write_text(dump(sources), encoding="utf-8")
    if baseline is not None:
        changes = changes_since(baseline, previous, sources, lang.en, out)
        (out / "changes.json").write_text(dump(changes), encoding="utf-8")
        result["changes"] = {
            kind: {name: sum(map(len, keys.values())) if kind == "lang" else len(keys)
                   for name, keys in groups.items()}
            for kind, groups in changes.items()
        }
    (out / "summary.json").write_text(dump(result), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=version_number, default="8.8")
    parser.add_argument("--pack", type=Path, default=PACK, help="Russian pack directory")
    parser.add_argument("--out", type=Path, help="Report directory (default: audit under the reference tree)")
    parser.add_argument("--baseline", type=Path, help="Prior audit directory with sources.json and en_us.zip")
    args = parser.parse_args()
    root = target(BASE, args.version)
    installed = json.loads((root / "instance.json").read_bytes())
    sync(root, args.version, installed["fileID"], workers=5, offline=True)
    out = args.out or root / "audit"
    report = audit(root / "minecraft", out, args.pack, baseline=args.baseline)
    print(f"ATM10 {args.version}: {report['lang']['missing']} language keys and "
          f"{report['quests']['missing']} quest language keys missing. See {out / 'summary.json'}")

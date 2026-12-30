#!/usr/bin/env python3
"""Offline update and checks for Bukvar's Minecraft Java language files."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED


SCHEMA = 1
GLOSSARY_SCHEMA = 1
GLOSSARY_PATH = Path("localization/bukvar-glossary.json")
LANG_PATH = re.compile(r"assets/(?!(?:\.|\.\.)/)([a-z0-9_.-]+)/lang/(en_us|ru_ru)\.json")
NAMESPACE = re.compile(r"[a-z0-9_.-]+")
MAX_FILE_BYTES = 32 * 1024 * 1024
PRINTF = re.compile(
    r"%%|%(?:([1-9][0-9]*)\$)?([-#+0,(<]*)([0-9]*)(\.[0-9]+)?"
    r"([tT][A-Za-z]|[bBhHsScCdoxXeEfgGaAn%])"
)
TOKENS = {
    "variable": re.compile(
        r"\$\{[^{}\n]+\}|\{\{[^{}\n]+\}\}|(?<!\{)\{[\w.:-]+\}(?!\})"
        r"|\{\s*\d+\s*,\s*(?:number|date|time)\s*(?:,[^{}\n]*)?\}"
    ),
    "resource_id": re.compile(r"(?<![\w:/%])(?:[a-z0-9_.-]+):[a-z0-9_./-]*[a-z0-9_/](?![\w/])"),
    # Patchouli puts the translated caption immediately after $(l:URL).
    "url": re.compile(r"""(?<=\$\(l:)https?://[^\s<>"')]+|https?://[^\s<>"']+"""),
}
ORDERED_TOKENS = {
    "patchouli": re.compile(r"\$\([^()\n]*\)"),
    # Capitalized UI prompts and ordinary phrases in angle brackets are labels.
    "tag": re.compile(
        r"<(?:/?[a-z][\w-]*|/[A-Za-z][\w-]*|[A-Za-z][\w-]*(?::[^<>\n]+|\s+[^<>\n]*=[^<>\n]*))\s*/?>"
        r"|<[A-Za-z][\w-]*\s*/>"
    ),
    "style_sequence": re.compile(r"§[0-9a-fk-orx]", re.I),
}
BRACKET_SLOT = re.compile(r"\[%(\d+)(?:(:|->)([^\[\]\n]*))?\]")
CHOICE = re.compile(r"\{\s*(\d+)\s*,\s*choice\s*,((?:[^{}\n]|\{[^{}\n]*\})*)\}")
BOOK_COLOR = re.compile(r"\[#\]\((#?[0-9a-f]{6}(?:[0-9a-f]{2})?)?\)", re.I)
AMP_STYLE = re.compile(r"&#[0-9a-f]{6}|&[0-9a-fk-orx]", re.I)
AMP_NAMESPACES = {
    "evilcraft", "evilcraftcompat", "integratedcrafting", "integrateddynamics",
    "integratedscripting", "integratedterminals", "integratedtunnels", "advancedperipherals",
}
LABEL_KEY = re.compile(r"(?:item|block|entity|effect|enchantment|fluid)\.[a-z0-9_-]+\.[a-z0-9_/-]+")
LATIN = re.compile(r"[A-Za-z]")
CYRILLIC = re.compile(r"[А-Яа-яЁё]")


class InputError(Exception):
    pass


def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def reject_constant(value):
    raise InputError(f"invalid JSON constant {value!r}")


def read_json(raw, label):
    try:
        # Validate strings as UTF-8 too: escaped lone surrogate code points are invalid text.
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=strict_object,
                           parse_constant=reject_constant)
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value
    except (ValueError, InputError, RecursionError) as error:
        raise InputError(f"{label}: {error}") from error


def language_object(raw, label):
    value = read_json(raw, label)
    if not isinstance(value, dict):
        raise InputError(f"{label}: expected a top-level JSON object")
    return value


@contextmanager
def archive_tree(path):
    if isinstance(path, Path) and path.is_dir():
        assets = path / "assets"
        names = sorted(
            item.relative_to(path).as_posix()
            for item in assets.rglob("*")
            if item.is_file()
        )
        yield names, lambda name: (path / name).read_bytes()
        return

    with ZipFile(path) as archive:
        members = [member for member in archive.infolist() if not member.is_dir()]
        by_name = {}
        duplicates = set()
        for member in members:
            if member.filename in by_name:
                duplicates.add(member.filename)
            by_name[member.filename] = member

        def read_member(name):
            if name in duplicates:
                raise InputError(f"{path}: duplicate ZIP member {name}")
            member = by_name[name]
            if member.file_size > MAX_FILE_BYTES:
                raise InputError(f"{path}: oversized language file {name}")
            return archive.read(member)

        yield sorted(by_name), read_member


def language_tree(path, locale, selected=None):
    if isinstance(path, Path) and path.is_dir() and not (path / "assets").is_dir():
        raise InputError(f"{path}: expected an assets/ directory at the root")
    records = {}
    with archive_tree(path) as (names, read):
        for name in names:
            match = LANG_PATH.fullmatch(name)
            if not match:
                continue
            namespace, language = match.groups()
            if language != locale or (selected and namespace not in selected):
                continue
            raw = read(name)
            if len(raw) > MAX_FILE_BYTES:
                raise InputError(f"{path}: oversized language file {name}")
            records[namespace] = (language_object(raw, f"{path}!{name}"), sha256(raw).hexdigest())
    return records


def values(tree, namespace):
    return tree.get(namespace, ({}, None))[0]


def digest(tree, namespace):
    return tree.get(namespace, ({}, None))[1]


def write_new_file(path, data):
    with path.open("xb") as file:
        try:
            file.write(data)
        except OSError:
            file.close()
            path.unlink()
            raise


def write_zip(path, files):
    with path.open("xb") as file:
        try:
            with ZipFile(file, "w", compression=ZIP_DEFLATED) as archive:
                for name, content in sorted(files.items()):
                    archive.writestr(name, content)
        except (OSError, ValueError, RuntimeError):
            file.close()
            path.unlink()
            raise


def report(result):
    sys.stdout.buffer.write(json_bytes(result))
    return 0


def inventory(args):
    groups = Counter()
    with archive_tree(args.pack) as (names, _):
        for name in names:
            match = LANG_PATH.fullmatch(name)
            if match:
                groups[f"lang_{match[2]}"] += 1
            elif re.match(r"assets/[^/]+/patchouli_books/", name):
                groups["patchouli"] += 1
            elif re.match(r"assets/[^/]+/ae2guide/", name):
                groups["ae2guide"] += 1
            elif name.startswith(("quests_ru/", "config/ftbquests/")):
                groups["ftb_quests"] += 1
            else:
                groups["other"] += 1
    # Resource pack directories can also ship quests beside assets/.
    if args.pack.is_dir():
        groups["other"] += sum(path.is_file() for path in args.pack.iterdir())
        for relative in ("quests_ru", "config/ftbquests"):
            groups["ftb_quests"] += sum(
                path.is_file() for path in (args.pack / relative).rglob("*")
            )
    ru = language_tree(args.pack, "ru_ru")
    total = sum(len(entries) for entries, _ in ru.values())
    non_string = {
        namespace: [key for key, value in entries.items() if not isinstance(value, str)]
        for namespace, (entries, _) in ru.items()
    }
    non_string = {namespace: keys for namespace, keys in non_string.items() if keys}
    structured_count = sum(map(len, non_string.values()))
    return report({"path": str(args.pack), "files": dict(groups), "ru_records": total,
                   "ru_strings": total - structured_count, "ru_non_string": structured_count,
                   "non_string_keys": non_string})


def snapshot(args):
    # In isolated mode import only from the tools directory beside this script.
    if sys.flags.isolated:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    from atm10_audit import resolve_jarjar

    merged = defaultdict(dict)
    provenance = {}
    jar_paths = sorted(path for path in args.jar_dir.glob("*") if path.suffix.lower() == ".jar")
    if not args.jar_dir.is_dir() or not jar_paths:
        raise InputError(f"{args.jar_dir}: no JARs found in the selected mods directory")
    def collect(source, jar):
        for namespace, (strings, _) in language_tree(jar, "en_us").items():
            namespace_entries = merged[namespace]
            for key, value in strings.items():
                entry = (namespace, key)
                if key in namespace_entries and json_bytes(namespace_entries[key]) != json_bytes(value):
                    raise InputError(
                        f"{namespace}/{key}: conflicting en_us values in "
                        f"{provenance[entry]} and {source}"
                    )
                namespace_entries[key] = value
                provenance[entry] = source

    for path in jar_paths:
        collect(path.name, path)
    for label, raw in resolve_jarjar(jar_paths):
        collect(label, BytesIO(raw))
    for overlay in args.overlay:
        overlay_tree = language_tree(overlay, "en_us")
        if not overlay_tree:
            raise InputError(f"{overlay}: no en_us resources found at assets/*/lang/en_us.json")
        for namespace, (strings, _) in overlay_tree.items():
            merged[namespace].update(strings)
    if not merged:
        raise InputError("snapshot contains no en_us language files")
    write_zip(args.out, {
        f"assets/{namespace}/lang/en_us.json": json_bytes(strings)
        for namespace, strings in merged.items()
    })
    return report({"snapshot": str(args.out), "namespaces": len(merged),
                   "strings": sum(map(len, merged.values()))})


def printf_tokens(text):
    tokens = Counter()
    next_implicit = 1
    previous = None
    for match in PRINTF.finditer(text):
        if match[0] == "%%":
            tokens[(0, "", "", "", "%")] += 1
            continue
        position, flags, width, precision, conversion = match.groups()
        if conversion in {"n", "%"}:
            slot = 0
        elif "<" in flags:
            slot = previous
        elif position:
            slot = int(position)
        else:
            slot = next_implicit
            next_implicit += 1
        if conversion not in {"n", "%"}:
            previous = slot
        tokens[(slot, "".join(sorted(flags.replace("<", ""))), width, precision or "",
                conversion)] += 1
    return tokens


def bracket_slots(text):
    """Keep the argument, mode and number of alternatives, allowing translated labels."""
    return Counter((slot, mode, variants.count("|") + 1 if mode else 0)
                   for slot, mode, variants in BRACKET_SLOT.findall(text))


def choices(text):
    """ChoiceFormat translates the text after each limit. Preserve the branches."""
    return Counter((slot, tuple(re.split(r"(?<=[#<≤])", part, maxsplit=1)[0].strip()
                                for part in options.split("|")))
                   for slot, options in CHOICE.findall(text))


def amp_spans(text):
    """Closed styled phrases may move as units. Retain the order within each span."""
    spans = Counter()
    current = []
    for code in AMP_STYLE.findall(TOKENS["url"].sub("", text)):
        current.append(code.lower())
        if current[-1] in ("&0", "&r"):
            spans[tuple(current)] += 1
            current = []
    return spans, current


def token_checks(source, translation, namespace):
    issues = []
    if source.strip() and not translation.strip():
        issues.append("empty_translation")
    if printf_tokens(source) != printf_tokens(translation):
        issues.append("printf_arguments")
    if bracket_slots(source) != bracket_slots(translation):
        issues.append("bracket_slot")
    if BOOK_COLOR.findall(source.lower()) != BOOK_COLOR.findall(translation.lower()):
        issues.append("book_color")
    for name, pattern in TOKENS.items():
        left = pattern.findall(source)
        right = pattern.findall(translation)
        if name == "url":
            left = [url.rstrip(".,;:!?)]}") for url in left]
            right = [url.rstrip(".,;:!?)]}") for url in right]
        if name == "resource_id" and namespace == "redstonepen":
            # "sneak:allow center-connectors" is a key binding, not a registry entry.
            left = [v for v in left if v != "sneak:allow"]
            right = [v for v in right if v != "sneak:allow"]
        if Counter(left) != Counter(right) or (name == "variable" and choices(source) != choices(translation)):
            issues.append(name)
    for name, pattern in ORDERED_TOKENS.items():
        if pattern.findall(source) != pattern.findall(translation):
            issues.append(name)
    if namespace in AMP_NAMESPACES and amp_spans(source) != amp_spans(translation):
        issues.append("amp_style_sequence")
    for token, name in (("\n", "line_breaks"), ("\\n", "literal_backslash_n"),
                        ("\t", "tabs"), ("\\t", "literal_backslash_t")):
        if source.count(token) != translation.count(token):
            issues.append(name)
    return issues


def component_checks(source, translation, namespace):
    """Validate a chat tree. Only literal content may be translated."""
    issues = set()

    def compare(en, ru, literal):
        if type(en) is not type(ru):
            issues.add("component_type")
        elif isinstance(en, list):
            if len(en) != len(ru):
                issues.add("component_length")
            for left, right in zip(en, ru):
                compare(left, right, literal)
        elif isinstance(en, dict):
            if en.keys() != ru.keys():
                issues.add("component_fields")
            for key in en.keys() & ru.keys():
                compare(en[key], ru[key], key in {"text", "extra", "with", "fallback"})
        elif literal and isinstance(en, str):
            issues.update(token_checks(en, ru, namespace))
        elif en != ru:
            issues.add("component_value")

    compare(source, translation, True)
    return sorted(issues)


def plan(args):
    selected = set(args.namespace)
    if args.old_en and args.old_en.samefile(args.new_en):
        raise InputError("old and new snapshots are the same file; use --missing-only for coverage")
    old = {} if args.missing_only else language_tree(args.old_en, "en_us", selected)
    new = language_tree(args.new_en, "en_us", selected)
    ru = language_tree(args.ru, "ru_ru", selected)
    if not new:
        raise InputError("new English snapshot contains no selected language files")
    if selected - new.keys():
        raise InputError(f"namespaces missing from new English snapshot: {sorted(selected - new.keys())}")
    if not old and not (args.allow_missing_old or args.missing_only):
        raise InputError("old English snapshot contains no selected files; see --allow-missing-old")
    jobs = {}
    tracked = {}
    counts = Counter()
    attention = {"baseline_unknown": {}, "orphan_ru": {}, "removed_en": {}, "non_string": {}}
    for namespace in sorted(old.keys() | new.keys() | ru.keys()):
        previous, current, russian = (values(tree, namespace) for tree in (old, new, ru))
        memory = defaultdict(list)
        for key in sorted(previous.keys() & russian.keys()):
            source, translation = previous[key], russian[key]
            if isinstance(source, str) and isinstance(translation, str):
                if translation.strip() and translation != source:
                    memory[source].append(key)
        items = []
        for key, english in sorted(current.items()):
            old_english = previous.get(key)
            prior = russian.get(key)
            has_structured_data = (
                not isinstance(english, str)
                or (key in previous and not isinstance(old_english, str))
                or (key in russian and not isinstance(prior, str))
            )
            if has_structured_data:
                attention["non_string"].setdefault(namespace, []).append(key)
                counts["non_string"] += 1
                continue
            if args.missing_only and key in russian:
                counts["present_ru"] += 1
                continue
            if args.missing_only:
                reason = "missing_ru"
            elif key not in russian:
                reason = "added" if key not in previous else "missing_ru"
            elif key not in previous:
                attention["baseline_unknown"].setdefault(namespace, []).append(key)
                counts["baseline_unknown"] += 1
                continue
            elif old_english != english:
                reason = "changed_en"
            else:
                counts["retained_ru"] += 1
                continue
            candidates = [
                {"key": other, "ru": russian[other]}
                for other in memory.get(english, [])[:4] if other != key
            ][:3]
            items.append({"namespace": namespace, "key": key, "reason": reason,
                          "en": english, "old_en": old_english, "prior_ru": prior,
                          "memory": candidates})
            counts[reason] += 1
        for kind, keys in (("orphan_ru", russian.keys() - current.keys()),
                           ("removed_en", previous.keys() - current.keys())):
            if keys:
                attention[kind][namespace] = sorted(keys)
                counts[kind] += len(keys)
        if items:
            tracked[namespace] = {"new_en": digest(new, namespace), "ru": digest(ru, namespace)}
            for start in range(0, len(items), args.batch_size):
                data = json_bytes({"schema": SCHEMA, "items": items[start:start + args.batch_size]})
                checksum = sha256(data).hexdigest()
                jobs[f"{len(jobs) + 1:04d}-{checksum[:12]}.json"] = (checksum, data)

    args.run.mkdir()
    (args.run / "jobs").mkdir()
    (args.run / "answers").mkdir()
    for name, (_, data) in jobs.items():
        write_new_file(args.run / "jobs" / name, data)
    write_new_file(args.run / "attention.json", json_bytes(attention))
    # Written last. An interrupted or incomplete plan cannot be applied.
    manifest = {"schema": SCHEMA, "mode": "missing_only" if args.missing_only else "diff",
                "files": tracked, "jobs": {k: v[0] for k, v in jobs.items()},
                "counts": dict(counts)}
    data = json_bytes(manifest)
    write_new_file(args.run / "plan.json", data)
    write_new_file(args.run / "READY", sha256(data).hexdigest().encode("ascii"))
    return report({"run": str(args.run), "jobs": len(jobs), "counts": dict(counts)})


def read_job(path, expected=None):
    raw = path.read_bytes()
    actual = sha256(raw).hexdigest()
    if expected is not None and actual != expected:
        raise InputError(f"{path}: job changed after plan creation")
    value = read_json(raw, path)
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise InputError(f"{path}: unsupported job schema")
    return value["items"], actual


def read_answer(path, job_checksum):
    value = read_json(path.read_bytes(), path)
    if not isinstance(value, dict) or value.get("job_sha256") != job_checksum:
        raise InputError(f"{path}: job_sha256 must match the original job")
    rows = value.get("translations")
    if not isinstance(rows, list):
        raise InputError(f"{path}: expected a translations array")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"namespace", "key", "ru"}:
            raise InputError(f"{path}: each answer requires exactly namespace, key and ru")
        if any(not isinstance(value, str) for value in row.values()):
            raise InputError(f"{path}: namespace, key and ru must be strings")
        identity = (row["namespace"], row["key"])
        if identity in result:
            raise InputError(f"{path}: duplicate answer for {identity!r}")
        result[identity] = row["ru"]
    return result


def evaluate(items, answers):
    expected = {(item["namespace"], item["key"]) for item in items}
    missing = expected - answers.keys()
    unexpected = answers.keys() - expected
    if missing or unexpected:
        raise InputError(f"answer key mismatch; missing={sorted(missing)}, unexpected={sorted(unexpected)}")
    rows = []
    for item in items:
        identity = (item["namespace"], item["key"])
        translation = answers[identity]
        rows.append({
            **item, "ru": translation, "errors": token_checks(item["en"], translation, identity[0]),
            "same_as_en": translation == item["en"] and bool(item["en"].strip()),
            "same_as_prior_ru": translation == item["prior_ru"],
        })
    return rows


def glossary_path():
    cwd = Path.cwd()
    root = next((path for path in (cwd, *cwd.parents) if (path / ".git").exists()), cwd)
    return root / GLOSSARY_PATH


def spelling(text):
    return " ".join(text.split()).casefold()


def term_identity(term):
    return spelling(term["en"]), term["namespace"], term.get("key", "")


def validate_term(term, label):
    required = {"en", "ru"}
    allowed = required | {"namespace", "key", "note", "source"}
    if not isinstance(term, dict) or not required <= term.keys() <= allowed:
        raise InputError(f"{label}: expected en, ru and optional namespace, key, note, source")
    if any(not isinstance(value, str) or not value.strip() for value in term.values()):
        raise InputError(f"{label}: every term field must be a non-empty string")
    if any(char in term[field] for field in ("en", "ru") for char in "\r\n\t\x00"):
        raise InputError(f"{label}: en and ru must be single-line terms")
    result = {field: value.strip() for field, value in term.items()}
    namespace = result.setdefault("namespace", "*")
    if namespace != "*" and (not NAMESPACE.fullmatch(namespace) or namespace in {".", ".."}):
        raise InputError(f"{label}: invalid namespace {namespace!r}")
    if namespace == "*" and "key" in result:
        raise InputError(f"{label}: a key-specific term requires a namespace")
    return result


def load_terms(path, *, allow_legacy=False, unique_legacy=True):
    data = read_json(path.read_bytes(), path)
    legacy = isinstance(data, list) and allow_legacy
    if legacy:
        items = data
    elif (isinstance(data, dict) and set(data) == {"schema", "terms"}
          and type(data["schema"]) is int and data["schema"] == GLOSSARY_SCHEMA
          and isinstance(data["terms"], list)):
        items = data["terms"]
    else:
        raise InputError(f"{path}: expected glossary schema {GLOSSARY_SCHEMA} with a terms array")
    terms = [validate_term(row, f"{path}, term {index}") for index, row in enumerate(items, 1)]
    seen = set()
    for term in terms:
        identity = term_identity(term)
        if identity in seen and (not legacy or unique_legacy):
            raise InputError(f"{path}: duplicate term {identity!r}; use distinct scopes for variants")
        seen.add(identity)
    return terms


def scoped_terms(terms, namespace, key):
    selected = defaultdict(lambda: defaultdict(list))
    for term in terms:
        if term["namespace"] == "*":
            priority = 0
        elif term["namespace"] != namespace or ("key" in term and term["key"] != key):
            continue
        else:
            priority = 2 if "key" in term else 1
        selected[spelling(term["en"])][priority].append(term)
    return [term for group in selected.values() for term in group[max(group)]]


def save_terms(path, terms):
    ordered = sorted(terms, key=term_identity)
    data = json_bytes({"schema": GLOSSARY_SCHEMA, "terms": ordered})
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}-", delete=False) as file:
        temporary = Path(file.name)
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def glossary_write(args):
    path = (args.file or glossary_path()).resolve()
    incoming = []
    if args.action == "add":
        entry = {"en": args.en, "ru": args.ru, "namespace": args.namespace or "*"}
        entry.update({field: value for field in ("key", "note", "source")
                      if (value := getattr(args, field)) is not None})
        incoming = [validate_term(entry, "new term")]
    elif args.action == "import":
        incoming = load_terms(args.source_file, allow_legacy=True)

    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(path.name + ".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as error:
        raise InputError(f"{lock}: glossary is locked by another writer") from error
    try:
        exists = path.exists()
        stored = {term_identity(term): term for term in load_terms(path)} if exists else {}
        added = updated = 0
        for term in incoming:
            identity = term_identity(term)
            current = stored.get(identity)
            if current is None:
                stored[identity] = term
                added += 1
            elif getattr(args, "replace", False):
                merged = current | term
                if merged != current:
                    stored[identity] = merged
                    updated += 1
            elif term["ru"] != current["ru"]:
                raise InputError(
                    f"{identity!r}: approved {current['ru']!r}, proposed {term['ru']!r}; "
                    "specify a distinct scope or explicitly allow replacement"
                )
        if not exists or added or updated:
            save_terms(path, stored.values())
    finally:
        lock.unlink()
    return report({"glossary": str(path), "terms": len(stored),
                   "created": not exists, "added": added, "updated": updated})


def glossary_lookup(args):
    path = args.file or glossary_path()
    if args.key and not args.namespace:
        raise InputError("--key requires --namespace")
    terms = [term for term in load_terms(path)
             if not args.term or spelling(term["en"]) == spelling(args.term)]
    if args.namespace:
        terms = scoped_terms(terms, args.namespace, args.key)
    return report({"glossary": str(path), "terms": sorted(terms, key=term_identity)})


def is_short_label(value, alphabet):
    return (isinstance(value, str) and alphabet.search(value) and len(value) <= 80
            and len(value.split()) <= 8 and not re.search(r"[%§<>{}&\r\n\t]|\$\(", value))


def glossary_suggest(args):
    path = args.file or glossary_path()
    approved = load_terms(path) if path.exists() or args.file else []
    by_spelling = defaultdict(list)
    for term in approved:
        by_spelling[spelling(term["en"])].append(term)
    selected = set(args.namespace)
    en = language_tree(args.en, "en_us", selected)
    ru = language_tree(args.ru, "ru_ru", selected)
    paired = en.keys() & ru.keys()
    if not paired or selected - paired:
        raise InputError("selected English and Russian snapshots must have matching namespaces")

    groups = {}
    for namespace in sorted(paired):
        english, russian = values(en, namespace), values(ru, namespace)
        for key in sorted(english.keys() & russian.keys()):
            left, right = english[key], russian[key]
            if not LABEL_KEY.fullmatch(key) or not (
                is_short_label(left, LATIN) and is_short_label(right, CYRILLIC)
            ):
                continue
            current = scoped_terms(by_spelling[spelling(left)], namespace, key)
            if any(term["ru"] == right.strip() for term in current):
                continue
            group = groups.setdefault((namespace, spelling(left)), {
                "namespace": namespace, "en": left.strip(), "variants": defaultdict(list),
                "approved": {},
            })
            group["variants"][right.strip()].append(key)
            for term in current:
                group["approved"][term_identity(term)] = term
    candidates = []
    for _, group in sorted(groups.items()):
        variants = [{"ru": word, "keys": keys} for word, keys in sorted(group["variants"].items())]
        existing = list(group["approved"].values())
        candidates.append({**group, "variants": variants, "approved": existing,
                           "requires_resolution": bool(existing) or len(variants) > 1})
    write_new_file(args.out, json_bytes({"candidates": candidates}))
    return report({"report": str(args.out), "namespaces": len(paired), "candidates": len(candidates),
                   "requires_resolution": sum(item["requires_resolution"] for item in candidates)})


def review(args):
    items, checksum = read_job(args.job)
    if args.answer:
        rows = evaluate(items, read_answer(args.answer, checksum))
    else:
        rows = items
    path = args.glossary or glossary_path()
    result = {"job_sha256": checksum, "items": rows}
    if args.glossary or path.exists():
        terms = load_terms(path, allow_legacy=True, unique_legacy=False)
        indexed = defaultdict(list)
        for term in terms:
            phrase = r"[ \t]+".join(re.escape(word) for word in term["en"].split())
            pattern = re.compile(r"(?<!\w)" + phrase + r"(?!\w)", re.I)
            indexed[term["namespace"]].append((pattern, term))
        for row in rows:
            candidates = indexed["*"] + indexed[row["namespace"]]
            matching = [term for pattern, term in candidates if pattern.search(row["en"])]
            row["glossary"] = scoped_terms(matching, row["namespace"], row["key"])
        result["glossary"] = str(path)
    if args.report:
        write_new_file(args.report, json_bytes(result))
        result = {"job_sha256": checksum, "report": str(args.report), "items": len(rows)}
    report(result)
    return int(any(row.get("errors") for row in rows))


def apply(args):
    manifest_path = args.run / "plan.json"
    raw = manifest_path.read_bytes()
    if (args.run / "READY").read_text(encoding="ascii").strip() != sha256(raw).hexdigest():
        raise InputError("plan.json does not match the finalized run")
    manifest = read_json(raw, manifest_path)
    if not isinstance(manifest, dict) or manifest.get("schema") != SCHEMA:
        raise InputError("unsupported plan schema")

    tracked = manifest["files"]
    new = language_tree(args.new_en, "en_us", set(tracked)) if tracked else {}
    ru = language_tree(args.ru, "ru_ru", set(tracked)) if tracked else {}
    for namespace, hashes in tracked.items():
        if digest(new, namespace) != hashes["new_en"] or digest(ru, namespace) != hashes["ru"]:
            raise InputError(f"{namespace}: new English or current Russian file changed; create a new plan")

    expected = manifest["jobs"]
    job_dir = args.run / "jobs"
    answer_dir = args.run / "answers"
    present = {path.name for path in answer_dir.glob("*.json")}
    if present != expected.keys():
        raise InputError(f"answer file mismatch; missing={sorted(expected.keys() - present)}, "
                         f"unexpected={sorted(present - expected.keys())}")
    seen = set()
    changed = {}
    checked = 0
    errors = []
    for name, checksum in sorted(expected.items()):
        if not re.fullmatch(r"[0-9]{4,}-[0-9a-f]{12}\.json", name):
            raise InputError(f"invalid job filename {name!r}")
        items, _ = read_job(job_dir / name, checksum)
        rows = evaluate(items, read_answer(answer_dir / name, checksum))
        for row in rows:
            namespace, key = row["namespace"], row["key"]
            identity = (namespace, key)
            if identity in seen or namespace not in tracked or values(new, namespace).get(key) != row["en"]:
                raise InputError(f"inconsistent plan entry {identity!r}")
            seen.add(identity)
            checked += 1
            if row["errors"]:
                errors.append({"job": name, "namespace": namespace, "key": key,
                               "code": row["errors"]})
            elif values(ru, namespace).get(key) != row["ru"]:
                if namespace not in changed:
                    changed[namespace] = dict(values(ru, namespace))
                changed[namespace][key] = row["ru"]
    if errors:
        report({"checked": checked, "errors": errors})
        return 1
    output = {f"assets/{namespace}/lang/ru_ru.json": json_bytes(strings)
              for namespace, strings in changed.items()}
    write_zip(args.out, output)
    return report({"staged": str(args.out), "checked": checked, "files": len(output),
                   "changed_strings": sum(
                       values(ru, namespace).get(key) != text
                       for namespace, strings in changed.items()
                       for key, text in strings.items()
                   )})


def qa(args):
    selected = set(args.namespace)
    en = language_tree(args.en, "en_us", selected)
    ru = language_tree(args.ru, "ru_ru", selected)
    if not en:
        raise InputError("English snapshot contains no selected language files")
    if selected - en.keys():
        raise InputError(f"namespaces missing from English snapshot: {sorted(selected - en.keys())}")
    if args.overlay_only and not ru:
        raise InputError("Russian overlay contains no selected language files")
    counts = Counter()
    details = []
    errors = 0
    for namespace in sorted(en.keys() | ru.keys()):
        english, russian = values(en, namespace), values(ru, namespace)
        if args.overlay_only and namespace not in ru:
            continue
        for key in sorted(english.keys() | russian.keys()):
            if key not in russian:
                codes = ["missing_ru"]
                severity = "error" if args.require_complete else "warning"
            elif key not in english:
                codes = ["orphan_ru"]
                severity = "warning"
            elif not isinstance(english[key], str) or not isinstance(russian[key], str):
                counts["structured_compared"] += 1
                codes = component_checks(english[key], russian[key], namespace)
                severity = "error"
                if not codes and not isinstance(english[key], (list, dict)):
                    codes, severity = ["non_string"], "warning"
            else:
                counts["compared"] += 1
                codes = token_checks(english[key], russian[key], namespace)
                severity = "error"
                if not codes and russian[key] == english[key] and english[key].strip():
                    codes = ["same_as_en"]
                    severity = "warning"
            if codes:
                counts.update(codes)
                errors += severity == "error"
                details.append({"severity": severity, "namespace": namespace, "key": key, "codes": codes})
    result = {"errors": errors, "counts": dict(counts), "issues": details}
    if args.report:
        write_new_file(args.report, json_bytes(result))
        result = {"errors": errors, "counts": dict(counts), "report": str(args.report)}
    report(result)
    return int(bool(errors))


def namespace_arg(value):
    if not NAMESPACE.fullmatch(value) or value in {".", ".."}:
        raise argparse.ArgumentTypeError("expected a Minecraft namespace")
    return value


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("expected a positive integer")
    return number


def glossary_commands(command):
    parser = command.add_parser("glossary", help="manage the persistent project glossary")
    actions = parser.add_subparsers(dest="action", required=True)

    def action(name, function, help_text):
        sub = actions.add_parser(name, help=help_text)
        sub.add_argument("--file", type=Path, help=f"glossary path (default: {GLOSSARY_PATH.as_posix()})")
        sub.set_defaults(function=function)
        return sub

    action("init", glossary_write, "create or open the project glossary")
    lookup = action("lookup", glossary_lookup, "list terms or find an exact English term")
    lookup.add_argument("term", nargs="?")
    lookup.add_argument("--namespace", type=namespace_arg)
    lookup.add_argument("--key")
    add = action("add", glossary_write, "store one approved term")
    add.add_argument("--en", required=True)
    add.add_argument("--ru", required=True)
    add.add_argument("--namespace", type=namespace_arg)
    add.add_argument("--key")
    add.add_argument("--note")
    add.add_argument("--source")
    add.add_argument("--replace", action="store_true")
    batch = action("import", glossary_write, "store a reviewed set of terms")
    batch.add_argument("--from", type=Path, dest="source_file", required=True)
    batch.add_argument("--replace", action="store_true")
    suggest = action("suggest", glossary_suggest, "find candidates in existing language files")
    for name in ("en", "ru", "out"):
        suggest.add_argument(f"--{name}", type=Path, required=True)
    suggest.add_argument("--namespace", type=namespace_arg, action="append", default=[])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(function, help_text, required=()):
        sub = commands.add_parser(function.__name__, help=help_text)
        sub.set_defaults(function=function)
        for name in required:
            sub.add_argument(f"--{name}", type=Path, required=True)
        return sub

    command(inventory, "count resources in a Bukvar tree or ZIP", ["pack"])
    collect = command(snapshot, "collect English language files from mod JARs", ["jar-dir", "out"])
    collect.add_argument("--overlay", type=Path, action="append", default=[])

    prepare = command(plan, "classify changes and write independent translation jobs",
                      ["new-en", "ru", "run"])
    baseline = prepare.add_mutually_exclusive_group(required=True)
    baseline.add_argument("--old-en", type=Path)
    baseline.add_argument("--missing-only", action="store_true", help="plan gaps without comparing releases")
    prepare.add_argument("--namespace", type=namespace_arg, action="append", default=[])
    prepare.add_argument("--batch-size", type=positive, default=80)
    prepare.add_argument("--allow-missing-old", action="store_true")

    editor = command(review, "show a job with provenance, glossary and optional QA", ["job"])
    editor.add_argument("--answer", type=Path)
    editor.add_argument("--glossary", type=Path)
    editor.add_argument("--report", type=Path)
    command(apply, "validate and stage completed jobs in a new ZIP",
            ["run", "new-en", "ru", "out"])

    check = command(qa, "report structural differences and token corruption", ["en", "ru"])
    check.add_argument("--namespace", type=namespace_arg, action="append", default=[])
    check.add_argument("--require-complete", action="store_true")
    check.add_argument("--overlay-only", action="store_true")
    check.add_argument("--report", type=Path)
    glossary_commands(commands)
    args = parser.parse_args()
    try:
        return args.function(args)
    except (InputError, OSError, BadZipFile, RuntimeError, ValueError, KeyError) as error:
        print(f"bukvar: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

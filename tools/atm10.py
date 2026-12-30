"""Download an isolated ATM10 reference tree for translation audits. No game code runs."""
import argparse
import email.utils
import hashlib
import json
import re
import stat
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "dist" / "atm10"
PROJECT = 925200
LIMIT = 512 * 1024**2
AUDITED_OVERRIDES = ("kubejs", "config/ftbquests")


def target(root, name):
    parts = name.split("/")
    if any(p in {"", ".", ".."} or any(c in p for c in "\\:\x00") for p in parts):
        raise ValueError(f"Unsafe path {name!r}")
    path = root.joinpath(*parts)
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError(f"Path outside the instance: {name!r}")
    return path


def extract(z, root):
    size = 0
    max_total = 4 * LIMIT
    for entry in z.infolist():
        if not entry.filename.startswith("overrides/") or entry.is_dir():
            continue
        path = target(root, entry.filename.removeprefix("overrides/"))
        if stat.S_ISLNK(entry.external_attr >> 16) or size + entry.file_size > max_total:
            raise ValueError(f"Invalid override {entry.filename}")
        path.parent.mkdir(parents=True, exist_ok=True)
        dst = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        tmp = Path(dst.name)
        try:
            with dst, z.open(entry) as src:
                while chunk := src.read(min(1024**2, max_total - size + 1)):
                    size += len(chunk)
                    if size > max_total:
                        raise ValueError(f"Oversize override {entry.filename}")
                    dst.write(chunk)
                if dst.tell() != entry.file_size:
                    raise ValueError(f"Override length mismatch: {entry.filename}")
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def check_metadata(meta, project, file_id):
    if (meta["projectId"], meta["id"]) != (project, file_id):
        raise ValueError(f"Unexpected CurseForge entry for {project}/{file_id}")
    if not 0 < meta["fileLength"] <= LIMIT:
        raise ValueError("Invalid archive length")
    if not re.fullmatch(r"[^/\\:\x00-\x1f]+\.(?:jar|zip)", meta["fileName"], re.I):
        raise ValueError(f"Invalid archive name: {meta['fileName']!r}")


def verify(path, size, sha1=None):
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch for {path.name}")
    one, two = hashlib.sha1(), hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024**2), b""):
            one.update(chunk)
            two.update(chunk)
    if sha1 and one.hexdigest() != sha1:
        raise ValueError(f"SHA-1 mismatch for {path.name}")
    try:
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist()) > 4 * LIMIT or z.testzip():
                raise ValueError(f"Invalid ZIP size or CRC: {path.name}")
    except zipfile.BadZipFile as error:
        raise ValueError(f"Invalid ZIP: {path.name}") from error
    return {"sha1": one.hexdigest(), "sha256": two.hexdigest(), "size": size}


def save_checked(src, path, size, sha1=None):
    dst = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    tmp = Path(dst.name)
    try:
        with dst:
            remaining = size
            while chunk := src.read(min(1024**2, remaining + 1)):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError(f"Oversize response for {path.name}")
                dst.write(chunk)
        hashes = verify(tmp, size, sha1)
        tmp.replace(path)
        return hashes
    finally:
        tmp.unlink(missing_ok=True)


def destination(name, mods):
    if name.lower().endswith(".jar"):
        digest = mods.get(name, {}).get("modrinthHash", "")
        if not re.fullmatch("[0-9a-f]{40}", digest):
            raise ValueError(f"No SHA-1 in ATM10 modlist for {name}")
        return "mods", digest
    if name + " (resourcepack)" in mods:
        return "resourcepacks", None
    return "shaderpacks", None


class ForgeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if url.scheme != "https" or url.hostname not in {
            "www.curseforge.com", "edge.forgecdn.net", "mediafilez.forgecdn.net",
            "media.forgecdn.net", "mediafiles.forgecdn.net"
        }:
            raise ValueError("Unexpected CurseForge redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def retry_delay(headers, attempt):
    fallback = 2**(attempt + 1)
    value = headers.get("Retry-After") if headers else None
    if value is None:
        return fallback
    text = str(value).strip()
    if re.fullmatch(r"[0-9]+", text):
        return min(int(text), 120)
    try:
        when = email.utils.parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return fallback
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    delta = int((when - datetime.now(timezone.utc)).total_seconds())
    return min(max(delta, 0), 120)


def request(project, file_id, *, binary=False):
    if not all(type(n) is int and n > 0 for n in (project, file_id)):
        raise ValueError("Invalid project/file ID")
    url = f"https://www.curseforge.com/api/v1/mods/{project}/files/{file_id}"
    if binary:
        url += "/download"
    opener = urllib.request.build_opener(ForgeRedirect)
    for attempt in range(3):
        try:
            return opener.open(url, timeout=60)
        except urllib.error.HTTPError as error:
            if attempt == 2 or error.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(retry_delay(error.headers, attempt))
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**attempt)


def metadata(root, project, file_id, offline):
    cache = target(root, f"metadata/{file_id}.json")
    if cache.exists() or offline:
        content = cache.read_bytes()
    else:
        with request(project, file_id) as src:
            content = src.read(1024**2)
    data = json.loads(content)["data"]
    check_metadata(data, project, file_id)
    if not offline and not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(content)
    return data


def download(meta, path, sha1, offline):
    size = meta["fileLength"]
    if path.exists() or offline:
        try:
            return verify(path, size, sha1)
        except ValueError:
            if offline:
                raise
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        response = request(meta["projectId"], meta["id"], binary=True)
    except urllib.error.HTTPError as error:
        # Some old file endpoints return 404 even though the same pinned JAR
        # still exists on the publisher's CDN (e.g. ATM10 8.6 NoChatReports).
        if error.code != 404 or not sha1 or not path.name.lower().endswith(".jar"):
            raise
        error.close()
        group, item = divmod(meta["id"], 1000)
        name = urllib.parse.quote(meta["fileName"], safe="")
        url = f"https://mediafilez.forgecdn.net/files/{group}/{item}/{name}"
        response = urllib.request.build_opener(ForgeRedirect).open(url, timeout=60)
    with response as src:
        return save_checked(src, path, size, sha1)


def sync(root, version, file_id, workers, offline):
    """Assemble a clean audit snapshot, or check every file without the network."""
    mc = target(root, "minecraft")
    lock_path = target(root, "instance.json")
    old = json.loads(lock_path.read_bytes()) if lock_path.exists() else {}
    if offline and not old:
        raise ValueError("No complete instance to verify")
    meta = metadata(root, PROJECT, file_id, offline)
    if old and old["fileID"] != file_id:
        raise ValueError("This directory belongs to another release")
    package = target(root, meta["fileName"])
    hashes = download(meta, package, old.get("package", {}).get("sha1"), offline)
    if old and old["package"] != hashes:
        raise ValueError("The downloaded pack differs from the original")
    files = {}
    with zipfile.ZipFile(package) as z:
        manifest = json.loads(z.read("manifest.json"))
        if (manifest["name"], manifest["version"], manifest["overrides"]) != (
            "All the Mods 10", version, "overrides"
        ):
            raise ValueError("Unexpected modpack or version")
        mods = json.loads(z.read("overrides/config/crash_assistant/modlist.json"))
        if not offline:
            extract(z, mc)
            target(root, "manifest.json").write_bytes(z.read("manifest.json"))
        elif target(root, "manifest.json").read_bytes() != z.read("manifest.json"):
            raise ValueError("Manifest differs from the archive")
        override_names = set()
        for entry in z.infolist():
            if not entry.filename.startswith("overrides/") or entry.is_dir():
                continue
            name = entry.filename.removeprefix("overrides/")
            override_names.add(name)
            path = target(mc, name)
            if offline and (path.stat().st_size != entry.file_size or path.read_bytes() != z.read(entry)):
                raise ValueError(f"Changed override: {name}")
            if name.startswith("mods/") and name.endswith(".jar"):
                _, sha1 = destination(path.name, mods)
                files[name] = {"source": "overrides", **verify(path, entry.file_size, sha1)}
        if offline:
            for subtree in AUDITED_OVERRIDES:
                folder = mc / subtree
                if not folder.is_dir():
                    continue
                for path in sorted(folder.rglob("*")):
                    if path.is_file():
                        rel = path.relative_to(mc).as_posix()
                        if rel not in override_names:
                            raise ValueError(f"Unexpected override file: {rel}")

    def install(entry):
        project, fid = entry["projectID"], entry["fileID"]
        info = metadata(root, project, fid, offline)
        name = info["fileName"]
        folder, sha1 = destination(name, mods)
        rel = f"{folder}/{name}"
        if old:
            sha1 = sha1 or old["files"][rel]["sha1"]
        digest = download(info, target(mc, rel), sha1, offline)
        return rel, {"projectID": project, "fileID": fid, **digest}

    failed = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [(entry, pool.submit(install, entry)) for entry in manifest["files"]]
        for entry, future in futures:
            try:
                rel, record = future.result()
                if rel in files:
                    raise ValueError(f"Duplicate destination {rel}")
                files[rel] = record
            except (OSError, KeyError, ValueError) as error:
                failed.append(f"{entry['projectID']}/{entry['fileID']} {error}")
    if failed:
        raise ValueError("Incomplete download. Retry after checking these files:\n" + "\n".join(failed))
    expected = {name for name in mods if name.endswith(".jar")}
    actual = {p.name for p in (mc / "mods").glob("*.jar")}
    if expected != actual:
        raise ValueError(f"Unexpected or missing mods: {sorted(expected ^ actual)}")
    lock = {"version": version, "fileID": file_id, "package": hashes, "minecraft": manifest["minecraft"],
            "files": dict(sorted(files.items()))}
    if old and old != lock:
        raise ValueError("Instance differs from the recorded checksums")
    if not old:
        lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return lock


def version_number(value):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", value):
        raise argparse.ArgumentTypeError("Expected a numeric ATM10 version such as 8.8")
    return value


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=version_number, default="8.8")
    parser.add_argument("--file-id", type=int, default=10433859, help="ATM10 client ZIP file ID on CurseForge")
    parser.add_argument("--check", action="store_true", help="Verify existing download entirely offline")
    args = parser.parse_args()
    folder = target(BASE, args.version)
    try:
        index = sync(folder, args.version, args.file_id, 5, args.check)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"ATM10 {args.version}: {len(index['files'])} archives verified in {folder / 'minecraft'}")

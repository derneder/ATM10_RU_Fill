import email.utils
import hashlib
import io
import json
import tempfile
import unittest
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import atm10


def archive(name="assets/mod/lang/en_us.json", data=b"{}"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, data)
    return buf.getvalue()


class TestFiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_extract_keeps_structure(self):
        with zipfile.ZipFile(io.BytesIO(archive("overrides/kubejs/assets/mod/test.json"))) as z:
            atm10.extract(z, self.root)
        self.assertEqual((self.root / "kubejs/assets/mod/test.json").read_bytes(), b"{}")

    def test_extract_failure_preserves_previous_file(self):
        target = self.root / "old.json"
        target.write_bytes(b"previous")
        broken = archive("overrides/old.json").replace(b"{}", b"xx")
        with zipfile.ZipFile(io.BytesIO(broken)) as z:
            with self.assertRaises(zipfile.BadZipFile):
                atm10.extract(z, self.root)
        self.assertEqual(target.read_bytes(), b"previous")
        self.assertEqual(list(self.root.iterdir()), [target])

    def test_unsafe_archive_paths(self):
        for path in ["../test", "foo/../../test", "/test", r"..\test", "C:/bad"]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                with zipfile.ZipFile(io.BytesIO(archive("overrides/" + path))) as z:
                    atm10.extract(z, self.root)

    def test_bad_file_metadata(self):
        data = {"projectId": 10, "id": 20, "fileLength": 129, "fileName": "xx.jar"}
        atm10.check_metadata(data, 10, 20)
        for override in ({"projectId": 9}, {"id": 21}, {"fileName": "../xx.jar"},
                         {"fileLength": 0}, {"fileName": "xx.exe"}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                atm10.check_metadata(data | override, 10, 20)

    def test_reject_bad_download_without_publishing(self):
        path = self.root / "bad.jar"
        raw = archive()
        with self.assertRaises(ValueError):
            atm10.save_checked(io.BytesIO(raw), path, len(raw), "0" * 40)
        self.assertFalse(path.exists())
        with self.assertRaises(ValueError):
            atm10.save_checked(io.BytesIO(raw), path, len(raw) + 1)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_unhashed_zip_checks_crc(self):
        broken = archive().replace(b"{}", b"xx")
        with self.assertRaises(ValueError):
            atm10.save_checked(io.BytesIO(broken), self.root / "bad.zip", len(broken))
        self.assertEqual(list(self.root.iterdir()), [])

    def test_verify_checks_crc_even_when_sha1_matches(self):
        broken = archive().replace(b"{}", b"xx")
        path = self.root / "corrupt.jar"
        path.write_bytes(broken)
        sha1 = hashlib.sha1(broken).hexdigest()
        with self.assertRaises(ValueError):
            atm10.verify(path, len(broken), sha1)

    def test_extract_enforces_actual_uncompressed_byte_limit(self):
        class SpoofedZip:
            def __init__(self, payload):
                self._info = zipfile.ZipInfo("overrides/kubejs/assets/mod/big.json")
                self._info.file_size = 1  # Declared smaller than actual stream.
                self._payload = payload

            def infolist(self):
                return [self._info]

            def open(self, entry):
                return io.BytesIO(self._payload)

        with mock.patch.object(atm10, "LIMIT", 32):
            with self.assertRaises(ValueError):
                atm10.extract(SpoofedZip(b"x" * 256), self.root)
        self.assertFalse((self.root / "kubejs/assets/mod/big.json").exists())

    def test_retry_delay_handles_integer_http_date_and_invalid(self):
        self.assertEqual(atm10.retry_delay({"Retry-After": "7"}, 0), 7)
        future = datetime.now(timezone.utc) + timedelta(seconds=15)
        delay = atm10.retry_delay({"Retry-After": email.utils.format_datetime(future)}, 0)
        self.assertTrue(1 <= delay <= 20)
        self.assertEqual(atm10.retry_delay({"Retry-After": "not-a-number"}, 1), 4)
        self.assertEqual(atm10.retry_delay({}, 2), 8)

    def test_forge_redirect_allows_curseforge_and_rejects_untrusted(self):
        handler = atm10.ForgeRedirect()
        req = urllib.request.Request("https://www.curseforge.com/api/v1/mods/1/files/2/download")
        ok = handler.redirect_request(req, None, 302, "Found", {}, "https://mediafilez.forgecdn.net/a.jar")
        self.assertEqual(ok.full_url, "https://mediafilez.forgecdn.net/a.jar")
        for bad in ("http://mediafilez.forgecdn.net/a.jar", "https://evil.example.com/a.jar"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                handler.redirect_request(req, None, 302, "Found", {}, bad)

    def test_clean_cache_reusable_and_detect_corrupt(self):
        path = self.root / "good.jar"
        raw = archive()
        sha1 = hashlib.sha1(raw).hexdigest()
        atm10.save_checked(io.BytesIO(raw), path, len(raw), sha1)
        self.assertEqual(atm10.verify(path, len(raw), sha1)["sha256"], hashlib.sha256(raw).hexdigest())
        path.write_bytes(b"*" * len(raw))
        with self.assertRaises(ValueError):
            atm10.verify(path, len(raw), sha1)

    def test_select_loader_files_from_modlist(self):
        mods = {"aa.jar": {"modrinthHash": "1" * 40}, "textures.zip (resourcepack)": {}}
        self.assertEqual(atm10.destination("aa.jar", mods), ("mods", "1" * 40))
        self.assertEqual(atm10.destination("textures.zip", mods), ("resourcepacks", None))
        self.assertEqual(atm10.destination("shader.zip", mods), ("shaderpacks", None))
        with self.assertRaises(ValueError):
            atm10.destination("wrong.jar", mods)

    def test_cache_hit_and_integrity(self):
        raw = archive()
        path = self.root / "res.zip"
        path.write_bytes(raw)
        meta = {"projectId": 10, "id": 20, "fileName": path.name, "fileLength": len(raw)}
        result = atm10.download(meta, path, None, offline=True)
        self.assertEqual(result["sha1"], hashlib.sha1(raw).hexdigest())
        with self.assertRaises(ValueError):
            atm10.download(meta, path, "f" * 40, offline=True)
        self.assertEqual(path.read_bytes(), raw)

    def test_missing_download_link_retries_only_pinned_jars_at_official_cdn(self):
        raw = archive()
        path = self.root / "mod 1.jar"
        meta = {"projectId": 10, "id": 5885735, "fileName": path.name, "fileLength": len(raw)}
        error = urllib.error.HTTPError("url", 404, "Not Found", {}, None)
        sha1 = hashlib.sha1(raw).hexdigest()
        with mock.patch.object(atm10, "request", side_effect=error), \
                mock.patch.object(urllib.request.OpenerDirector, "open", return_value=io.BytesIO(raw)) as cdn:
            with self.assertRaises(urllib.error.HTTPError):
                atm10.download(meta, path, None, False)
            cdn.assert_not_called()
            self.assertEqual(atm10.download(meta, path, sha1, False)["sha1"], sha1)
            cdn.assert_called_once_with("https://mediafilez.forgecdn.net/files/5885/735/mod%201.jar", timeout=60)


class TestInstance(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "metadata").mkdir()
        (self.root / "minecraft/mods").mkdir(parents=True)
        raw = archive()
        digest = hashlib.sha1(raw).hexdigest()
        manifest = {"version": "8.8", "name": "All the Mods 10", "minecraft": {"version": "1.21.1"},
                    "files": [{"projectID": 3, "fileID": 4}], "overrides": "overrides"}
        mods = {name: {"modrinthHash": digest} for name in ("inside.jar", "separate.jar")}
        package = self.root / "test.zip"
        with zipfile.ZipFile(package, "w") as z:
            z.writestr("manifest.json", json.dumps(manifest))
            z.writestr("overrides/config/crash_assistant/modlist.json", json.dumps(mods))
            z.writestr("overrides/mods/inside.jar", raw)
        mod = self.root / "minecraft/mods/separate.jar"
        mod.write_bytes(raw)
        for project, file_id, path in [(atm10.PROJECT, 1, package), (3, 4, mod)]:
            data = {"projectId": project, "id": file_id, "fileName": path.name, "fileLength": path.stat().st_size}
            (self.root / f"metadata/{file_id}.json").write_text(json.dumps({"data": data}))

    def test_build_then_offline_verify(self):
        result = atm10.sync(self.root, "8.8", 1, 1, False)
        self.assertEqual(len(result["files"]), 2)
        self.assertEqual(result, atm10.sync(self.root, "8.8", 1, 1, True))
        (self.root / "minecraft/mods/inside.jar").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            atm10.sync(self.root, "8.8", 1, 1, True)

    def test_reject_wrong_version_and_extra_jar(self):
        with self.assertRaises(ValueError):
            atm10.sync(self.root, "8.9", 1, 1, False)
        (self.root / "minecraft/mods/extra.jar").write_bytes(archive())
        with self.assertRaises(ValueError):
            atm10.sync(self.root, "8.8", 1, 1, False)

    def test_offline_sync_rejects_extra_files_in_audited_overrides(self):
        atm10.sync(self.root, "8.8", 1, 1, False)
        for rel in (
            "minecraft/kubejs/assets/mod/lang/en_us.json",
            "minecraft/config/ftbquests/quests/lang/en_us/extra.snbt",
        ):
            extra = self.root / rel
            extra.parent.mkdir(parents=True, exist_ok=True)
            extra.write_text("{}\n", encoding="utf-8")
            with self.subTest(rel=rel), self.assertRaises(ValueError):
                atm10.sync(self.root, "8.8", 1, 1, True)
            extra.unlink()

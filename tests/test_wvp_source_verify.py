import gzip
import importlib.util
import io
import subprocess
import tarfile
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

SPEC = importlib.util.spec_from_file_location(
    "wvp_source_verify",
    ROOT / "tools/wvp_source_verify.py",
)

mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

TAG = "v0.6.0"
PREFIX = "wvp-" + TAG


class SourceVerificationTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()

        self.git("init", "-q")
        self.git("config", "user.name", "WVP Test")
        self.git(
            "config",
            "user.email",
            "test@example.invalid",
        )
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.filemode", "true")

        (self.repo / "a.txt").write_bytes(b"abc")

        exe = self.repo / "run.sh"
        exe.write_bytes(b"exit 0\n")
        exe.chmod(0o755)

        self.git("add", ".")
        self.git("commit", "-qm", "test vector")

        self.commit = self.git(
            "rev-parse",
            "HEAD",
        ).decode().strip()

        self.artifact = self.root / "source.tar.gz"

    def git(self, *args):
        return subprocess.check_output(
            [
                "git",
                "-C",
                str(self.repo),
                *args,
            ],
            stderr=subprocess.PIPE,
        )

    def real_archive(self):
        raw = self.git(
            "archive",
            "--format=tar",
            "--prefix=" + PREFIX + "/",
            self.commit,
        )

        self.artifact.write_bytes(
            gzip.compress(raw, mtime=0)
        )

        return raw

    def rows(self):
        return [
            (
                PREFIX,
                b"",
                0o755,
                tarfile.DIRTYPE,
            ),
            (
                PREFIX + "/a.txt",
                b"abc",
                0o644,
                tarfile.REGTYPE,
            ),
            (
                PREFIX + "/run.sh",
                b"exit 0\n",
                0o755,
                tarfile.REGTYPE,
            ),
        ]

    def custom_archive(self, rows):
        raw = io.BytesIO()

        with tarfile.open(
            fileobj=raw,
            mode="w",
        ) as archive:

            for name, data, mode, kind in rows:

                info = tarfile.TarInfo(name)
                info.mode = mode
                info.type = kind

                if kind == tarfile.REGTYPE:
                    info.size = len(data)

                    archive.addfile(
                        info,
                        io.BytesIO(data),
                    )

                else:
                    if kind in (
                        tarfile.SYMTYPE,
                        tarfile.LNKTYPE,
                    ):
                        info.linkname = "/etc/passwd"

                    archive.addfile(info)

        self.artifact.write_bytes(
            gzip.compress(
                raw.getvalue(),
                mtime=0,
            )
        )

    def verify(self, commit=None):
        return mod.verify(
            self.repo,
            commit or self.commit,
            TAG,
            self.artifact,
        )

    def test_real_git_archive(self):
        self.real_archive()

        report = self.verify()

        self.assertEqual(
            report["status"],
            "verified-source-content",
        )

        self.assertEqual(
            report["source_commit"],
            self.commit,
        )

        self.assertEqual(
            report["file_count"],
            2,
        )

        self.assertEqual(
            report,
            self.verify(),
        )

        self.assertTrue(
            all(
                value is False
                for value in report["claims"].values()
            )
        )

    def test_valid_custom_archive(self):
        self.custom_archive(self.rows())

        self.assertEqual(
            self.verify()["file_count"],
            2,
        )

    def test_adversarial_archives(self):
        rows = self.rows()

        def regular(path, data=b"x", mode=0o644):
            return (
                path,
                data,
                mode,
                tarfile.REGTYPE,
            )

        attacks = {
            "missing-file": rows[:-1],

            "extra-file": rows + [
                regular(PREFIX + "/extra")
            ],

            "duplicate-file": rows + [rows[1]],

            "path-traversal": rows + [
                regular(PREFIX + "/../escape")
            ],

            "absolute-path": rows + [
                regular("/escape")
            ],

            "tampered-content": [
                rows[0],
                regular(
                    PREFIX + "/a.txt",
                    b"xyz",
                ),
                rows[2],
            ],

            "wrong-mode": [
                rows[0],
                rows[1],
                regular(
                    PREFIX + "/run.sh",
                    b"exit 0\n",
                    0o644,
                ),
            ],

            "special-mode": [
                rows[0],
                regular(
                    PREFIX + "/a.txt",
                    b"abc",
                    0o4644,
                ),
                rows[2],
            ],

            "symlink": [
                rows[0],
                (
                    PREFIX + "/a.txt",
                    b"",
                    0o777,
                    tarfile.SYMTYPE,
                ),
                rows[2],
            ],

            "hardlink": [
                rows[0],
                (
                    PREFIX + "/a.txt",
                    b"",
                    0o644,
                    tarfile.LNKTYPE,
                ),
                rows[2],
            ],

            "unexpected-directory": rows + [
                (
                    PREFIX + "/extra",
                    b"",
                    0o755,
                    tarfile.DIRTYPE,
                )
            ],

            "wrong-prefix": [
                (
                    "incorrect/" + row[0],
                    row[1],
                    row[2],
                    row[3],
                )
                for row in rows
            ],
        }

        for name, attack in attacks.items():

            with self.subTest(attack=name):
                self.custom_archive(attack)

                with self.assertRaises(ValueError):
                    self.verify()

    def test_invalid_commit(self):
        self.real_archive()

        with self.assertRaises(ValueError):
            self.verify("HEAD")

    def test_wrong_known_commit(self):
        self.real_archive()

        (self.repo / "a.txt").write_bytes(b"xyz")

        self.git("add", ".")
        self.git("commit", "-qm", "changed")

        another = self.git(
            "rev-parse",
            "HEAD",
        ).decode().strip()

        with self.assertRaises(ValueError):
            self.verify(another)

    def test_trailing_data(self):
        raw = self.real_archive()

        self.artifact.write_bytes(
            gzip.compress(
                raw + b"hidden-data",
                mtime=0,
            )
        )

        with self.assertRaises(ValueError):
            self.verify()

    def test_truncated_gzip(self):
        self.real_archive()

        data = self.artifact.read_bytes()
        self.artifact.write_bytes(data[:-8])

        with self.assertRaises(
            (ValueError, EOFError, OSError)
        ):
            self.verify()

    def test_decompression_budget(self):
        self.real_archive()

        with patch.object(
            mod,
            "MAX_TAR",
            1024,
        ):
            with self.assertRaises(ValueError):
                self.verify()

    def test_compression_budget(self):
        self.real_archive()

        with patch.object(
            mod,
            "MAX_ARCHIVE",
            16,
        ):
            with self.assertRaises(ValueError):
                self.verify()


if __name__ == "__main__":
    unittest.main()

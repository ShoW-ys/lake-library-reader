import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import reader


def rows(n):
    return [dict(title=f"卷 {i}", topic=i % 6, url=f"https://example.invalid/{i}.png",
                 review="PRIVATE_NOTE", page=19) for i in range(n)]


def cli(*args, text=""):
    return subprocess.run([sys.executable, str(ROOT / "reader.py"), *args], input=text,
                          capture_output=True, encoding="utf-8")


class ReaderTests(unittest.TestCase):
    def test_public_examples(self):
        def sample(ext):
            return (ROOT / "examples" / ("shelf." + ext)).read_text(encoding="utf-8")
        for ext in ("json", "tsv", "txt"):
            self.assertEqual(reader.encode(reader.parse(sample(ext), "湖畔示例")), sample("txt").strip())

    def test_compatibility(self):
        for n in range(1, 37):
            p = reader.playlist("清晨", rows(n))
            code = reader.encode(p)
            self.assertTrue(code.startswith("LW18|" if n <= 6 else "LW34|"))
            self.assertEqual(reader.parse(code), p)
            self.assertNotIn("PRIVATE", code)

    def test_split(self):
        for n in (1, 6, 7, 9, 36):
            src = json.dumps(dict(version=1, books=rows(n)))
            result = cli("split", text=src)
            self.assertEqual(result.returncode, 0, result.stderr)
            pages = json.loads(result.stdout)["codes"]
            self.assertEqual(len(pages), (n + 5) // 6)
            self.assertTrue(all(s.startswith("LW18|") for s in pages))
            self.assertEqual([b for s in pages for b in reader.parse(s)["books"]],
                             reader.parse(src)["books"])

    def test_invalid(self):
        for field, values in (
            ("title", [" ", "书|册", "<b>", "~", "书\n名", "🌊" * 25, 123]),
            ("topic", ["6", -1, True, 4.5, "other", []]),
            ("url", ["http://example.org/a", "https://user:pass@example.org/book",
                     "https://example.org/a?key=PRIVATE", "https://example.org/a#tag",
                     "https://example.org/a/..", "https://example.org/%2e/book",
                     "https://127.0.0.1/a", "https://foo.local/a", "https://example.org/",
                     "https://bad..host/a", "https://example.org/" + "书" * 20])):
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    reader.playlist("选读", [{**rows(1)[0], field: value}])
        for bad in ([], rows(37), rows(1) * 2):
            with self.assertRaises(ValueError):
                reader.playlist("选读", bad)
        for bad in ["LW34|选读|A~1~https://example.org/a", "LW18|X|X~诗歌~https://example.org/x",
                    "LW18|X|X~0~https://example.org/a\nb", "LW18|A", "x\ty", "{"]:
            with self.assertRaises(ValueError):
                reader.parse(bad)

    def test_unicode_url_and_bom(self):
        s = "\ufeff书\t诗歌\thttps://EXAMPLE.org/湖.png\r\n"
        self.assertEqual(reader.encode(reader.parse(s)), "LW18|我的选读|书~5~https://example.org/%E6%B9%96.png")

    def test_cli_privacy(self):
        raw = json.dumps(dict(version=1, books=rows(2)))
        encoded = json.loads(cli("encode", "--json", text=raw).stdout)
        self.assertEqual(encoded["count"], 2)
        decoded = cli("decode", text=encoded["code"])
        self.assertEqual(json.loads(decoded.stdout), reader.parse(raw))
        self.assertNotIn("PRIVATE", decoded.stdout)
        self.assertNotIn("page", decoded.stdout)
        bad = cli("encode", text="书\t诗歌\thttps://example.org/test?token=PRIVATE")
        self.assertEqual((bad.returncode, bad.stdout), (2, ""))
        self.assertNotIn("PRIVATE", bad.stderr)
        self.assertFalse(json.loads(bad.stderr)["ok"])

    def test_v42_preflight(self):
        code = reader.encode(reader.playlist("试读", rows(7)))
        report = json.loads(cli("validate", text=code).stdout)
        self.assertEqual(report["exampleRows"], list(range(1, 8)))
        self.assertFalse(report["networkChecked"])
        self.assertNotIn("https", str(report))
        for bad in ("github.com/a/b/blob/main/p.png", "example.org/x.HTML",
                    "example.org/x.htm", "example.org/x.Pdf"):
            with self.assertRaisesRegex(ValueError, "direct image"):
                reader.parse("书\t0\thttps://" + bad)
        with self.assertRaisesRegex(ValueError, r"book 2: duplicate URL .*book 1"):
            reader.parse("甲\t0\thttps://example.org/a\n乙\t0\thttps://EXAMPLE.org/a")

    def test_never_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "code.txt"
            args = ["encode", str(ROOT / "examples/shelf.json"), "-o", str(path)]
            self.assertEqual(cli(*args).returncode, 0)
            before = path.read_bytes()
            self.assertEqual(cli(*args).returncode, 3)
            self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()

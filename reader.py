"""Offline Lake Library playlists. Python 3.10+, standard library only."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit

TOPICS = ("综合", "小说", "历史", "科学", "艺术", "诗歌")
MAX_INPUT = 8_000_000


def units(text):
    return len(text.encode("utf-16-le")) // 2


def label(text, limit, field):
    if not isinstance(text, str) or not text.strip() or units(text) > limit:
        raise ValueError(f"{field}: expected 1..{limit} UTF-16 units")
    if re.search(r"[|~<>\x00-\x1f]", text):
        raise ValueError(f"{field}: reserved character")
    return text.strip()


def image_url(value, field):
    error = ValueError(f"{field}: expected a public HTTPS image path without credentials, query or fragment")
    if not isinstance(value, str) or not re.fullmatch(r"https://[A-Za-z0-9.-]{3,92}/[^@?#\s\\|~<>\x00-\x1f]+", value):
        raise error
    parts = urlsplit(value)
    host = parts.hostname
    if not host or "." not in host or not re.search("[a-z]$", host) or host.endswith((".local", ".localhost", ".internal")):
        raise error
    if any(not re.fullmatch("[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in host.split(".")):
        raise error
    if any(re.fullmatch(r"(?i)(?:\.|%2e){1,2}", x) for x in parts.path.split("/")):
        raise error
    path = parts.path.lower()
    if path.endswith((".html", ".htm", ".pdf")) or (host == "github.com" and "/blob/" in path):
        raise ValueError(f"{field}: use a direct image instead of a preview page or PDF")
    url = "https://" + host + quote(parts.path, safe="/!$%&'()*+,-.:;=[]^_")
    if len(url) > 180:
        raise error
    return url


def playlist(name, rows, version=None):
    name = label(name, 24, "name")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 36:
        raise ValueError("books: expected 1..36 entries")
    fmt = "LW18" if len(rows) <= 6 else "LW34"
    if version and version != fmt:
        raise ValueError("version and book count disagree")
    seen, books = {}, []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"book {i}: expected object")
        title = label(row.get("title"), 48, f"book {i} title")
        topic = row.get("topic")
        if type(topic) is int or isinstance(topic, str) and topic in tuple("012345"):
            if 0 <= int(topic) < 6:
                topic = TOPICS[int(topic)]
        if topic not in TOPICS:
            raise ValueError(f"book {i}: invalid topic")
        url = image_url(row.get("url"), f"book {i} url")
        if url in seen:
            raise ValueError(f"book {i}: duplicate URL (book {seen[url]})")
        seen[url] = i
        books.append(dict(title=title, topic=topic, url=url))
    return dict(name=name, books=books)


def encode(data):
    rows = data["books"]
    version = "LW18" if len(rows) <= 6 else "LW34"
    fields = [version, data["name"]]
    fields.extend(f"{b['title']}~{TOPICS.index(b['topic'])}~{b['url']}" for b in rows)
    code = "|".join(fields)
    if units(code) > (1700 if version == "LW18" else 8700):
        raise ValueError("playlist code too long")
    return code


def parse(text, name=None, kind="auto"):
    text = text.lstrip("\ufeff").strip("\r\n ")
    if kind == "auto":
        kind = "code" if text.startswith(("LW18|", "LW34|")) else "json" if text.startswith("{") else "tsv"
    if kind == "json":
        obj = json.loads(text)
        if not isinstance(obj, dict) or obj.get("version", 1) != 1:
            raise ValueError("expected a playlist or version 1 backup")
        return playlist(name if name is not None else obj.get("name", "我的选读"), obj.get("books"))
    version = None
    title = "我的选读"
    if kind == "code":
        if not text.startswith(("LW18|", "LW34|")) or re.search(r"[\x00-\x1f]", text):
            raise ValueError("expected a single LW18 or LW34 line")
        version, title, *lines = text.split("|")
        label(title, 24, "name")
        if units(text) > (1700 if version == "LW18" else 8700):
            raise ValueError("input code too long")
    else:
        lines = text.splitlines()
    rows = []
    for i, line in enumerate(lines, 1):
        cells = line.split("~" if version else "\t")
        if len(cells) != 3 or version and cells[1] not in tuple("012345"):
            raise ValueError(f"row {i}: check title, topic and URL")
        if not version:
            cells = [x.strip() for x in cells]
        rows.append(dict(zip(("title", "topic", "url"), cells)))
    return playlist(name if name is not None else title, rows, version)


def run(args):
    if args.input == "-":
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
    else:
        with Path(args.input).open("rb") as f:
            raw = f.read(MAX_INPUT + 1)
    if len(raw) > MAX_INPUT:
        raise ValueError("input larger than 8 MB")
    data = parse(raw.decode("utf-8-sig"), args.name, args.format)
    code = encode(data)
    books = data["books"]
    result = dict(ok=True, version=code[:4], count=len(books), pages=(len(books)+5)//6, units=units(code))
    if args.command == "validate":
        # Reserved example hosts are intentional in teaching material.
        result["exampleRows"] = [i for i, b in enumerate(books, 1)
                                 if urlsplit(b["url"]).hostname.endswith(".invalid")]
        result["networkChecked"] = False
    if args.command == "encode":
        if not args.json:
            return code
        result["code"] = code
    elif args.command == "decode":
        result = data
    elif args.command == "split":
        result["codes"] = [encode(dict(name=data["name"], books=books[i:i+6])) for i in range(0, len(books), 6)]
    return json.dumps(result, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["validate", "encode", "decode", "split"])
    parser.add_argument("input", nargs="?", default="-", help="UTF-8 file or - for stdin")
    parser.add_argument("--name", help="override playlist name")
    parser.add_argument("--format", choices=["auto", "code", "json", "tsv"], default="auto")
    parser.add_argument("--json", action="store_true", help="wrap encoded text in a JSON object")
    parser.add_argument("-o", "--output", type=Path, help="create a new file (never overwrite)")
    args = parser.parse_args()
    try:
        output = (run(args) + "\n").encode("utf-8")
        if args.output:
            with args.output.open("xb") as f:
                f.write(output)
        else:
            sys.stdout.buffer.write(output)
        return 0
    except (ValueError, RecursionError, OSError) as e:
        reason = type(e).__name__ if isinstance(e, (UnicodeError, OSError)) else str(e)
        print(json.dumps({"ok": False, "error": reason}), file=sys.stderr)
        return 3 if isinstance(e, OSError) else 2


if __name__ == "__main__":
    sys.exit(main())

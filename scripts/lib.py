"""Pure list handling. No network and no third-party packages."""

import html
import json
import re
import shutil
import unicodedata
from math import ceil
from pathlib import Path
from urllib.parse import unquote

CHUNK_SIZE = 500
# Published in manifest.json so other apps pick up an address change without a new release.
URL_TEMPLATE = "https://www.izkor.gov.il/en_{id}"
# Safety limits: a result outside them is treated as a broken fetch and nothing is published.
MIN_COUNT = 25_000
MAX_DROP = 0.01

LOC = re.compile(r"<loc>\s*([^<]+?)\s*</loc>")
SOLDIER_URL = re.compile(r"https?://(?:www\.)?izkor\.gov\.il/+([^/]+)/en_([0-9a-f]{32})/?")
HEBREW = re.compile(r"[֐-׿]")


def clean_name(slug):
    """izkor writes @ in page addresses where a Hebrew name has gershayim, as in ד״ר."""
    name = html.unescape(unquote(slug)).replace("@", "\u05f4")
    name = " ".join(name.split())
    # Other apps display these names: drop markup brackets and invisible control characters.
    name = "".join(c for c in name if c not in "<>" and unicodedata.category(c) not in ("Cc", "Cf"))
    return " ".join(name.split())


def extract_soldiers(xml):
    """Return {id: name}. A soldier page is /<Hebrew name>/en_<id>; English,
    cemetery and monument pages are skipped."""
    soldiers = {}
    for loc in LOC.findall(xml):
        match = SOLDIER_URL.fullmatch(loc)
        if match:
            name = clean_name(match[1])
            if HEBREW.search(name):
                soldiers[match[2]] = name
    return soldiers


def merge_stable(old_ids, new_ids):
    """Keep existing IDs in place so a weekly update rewrites only a few files."""
    wanted = set(new_ids)
    added = sorted(wanted - set(old_ids), reverse=True)  # pop() then yields ascending order
    out = list(old_ids)
    i = 0
    while i < len(out):
        if out[i] in wanted:
            i += 1
        elif added:
            out[i] = added.pop()
            i += 1
        else:
            last = out.pop()
            if i < len(out):
                out[i] = last  # the same slot is checked again
    return out + added[::-1]


def check_count(count, previous_count):
    if count < MIN_COUNT:
        raise ValueError(f"Only {count} soldier pages found (minimum {MIN_COUNT}). Keeping the old list.")
    if previous_count and count < previous_count * (1 - MAX_DROP):
        raise ValueError(f"Count dropped from {previous_count} to {count}. Keeping the old list.")


def read_list(directory):
    directory = Path(directory)
    manifest_file = directory / "manifest.json"
    if not manifest_file.exists():
        return []
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    ids = []
    for n in range(ceil(manifest["count"] / manifest["chunk"])):
        ids += json.loads((directory / f"{n}.json").read_text(encoding="utf-8"))
    return ids


def write_list(directory, items, today):
    """Build the new folder beside the old one, then swap them."""
    directory = Path(directory)
    next_dir = directory.with_name(directory.name + ".next")
    shutil.rmtree(next_dir, ignore_errors=True)
    next_dir.mkdir(parents=True)
    for n in range(ceil(len(items) / CHUNK_SIZE)):
        chunk = items[n * CHUNK_SIZE : (n + 1) * CHUNK_SIZE]
        (next_dir / f"{n}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    manifest = {"count": len(items), "chunk": CHUNK_SIZE, "checked": today, "url": URL_TEMPLATE}
    (next_dir / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    shutil.rmtree(directory, ignore_errors=True)
    next_dir.rename(directory)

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
# The search service refuses to page past 10,000 results, so larger year ranges are split.
MAX_RESULTS = 9_900
# Share of the list each field must cover, or the old details are kept. On 2026-12-11:
# death_label 100%, age_label 97.6%, rank 91.9%.
MIN_COVERAGE = {"death_label": 0.99, "age_label": 0.95, "rank": 0.85}


def clean_name(slug):
    """izkor writes @ in page addresses where a Hebrew name has gershayim, as in ד״ר."""
    return clean_text(html.unescape(unquote(slug)).replace("@", "\u05f4"))


def clean_text(text):
    """Other apps display this text: drop markup brackets and invisible control characters."""
    text = " ".join(str(text or "").split())
    text = "".join(c for c in text if c not in "<>" and unicodedata.category(c) not in ("Cc", "Cf"))
    return " ".join(text.split())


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


def make_detail(record):
    """Pick the published fields from one izkor search record. Anything missing is left out.
    The two labels are izkor's own wording, which is already right for gender and for
    those who died after their service."""
    detail = {}
    rank = clean_text(record.get("rank"))
    if rank:
        detail["rank"] = rank
    date = re.fullmatch(r"(\d{1,2})-(\d{1,2})-(\d{4})", str(record.get("death_date") or ""))
    if date:
        day, month, year = map(int, date.groups())
        if 1 <= day <= 31 and 1 <= month <= 12:
            detail["death_date"] = f"{year:04d}-{month:02d}-{day:02d}"
            dates = clean_text(record.get("fell_on_dates_label")).strip(" ,")
            if dates:
                detail["death_label"] = clean_text(f"{clean_text(record.get('service_label'))} {dates}")
    age = str(record.get("age") or "")
    if age.isdigit() and 0 < int(age) < 130:
        detail["age"] = int(age)
        label = clean_text(record.get("fell_on_age_label"))
        if label:
            detail["age_label"] = label
    return detail


def collect_records(search, low, high):
    """Return {id: detail} for deaths in the years low..high.
    search(low, high, page) returns (total, records)."""
    total, records = search(low, high, 0)
    if total > MAX_RESULTS:
        if low == high:
            raise ValueError(f"{total} results for the single year {low}: too many to page through.")
        middle = (low + high) // 2
        return {**collect_records(search, low, middle), **collect_records(search, middle + 1, high)}
    found, seen, page = {}, 0, 0
    while records:
        seen += len(records)
        for record in records:
            match = re.fullmatch(r"en_([0-9a-f]{32})", str(record.get("person_id")))
            if match:
                found[match[1]] = make_detail(record)
        if seen >= total:
            break
        page += 1
        _, records = search(low, high, page)
    return found


def write_details(directory, ids, details):
    """details/N.json holds {id: detail} for the same IDs as the list file N.json.
    Refuses to replace good details if any field has mostly disappeared."""
    for field, share in MIN_COVERAGE.items():
        covered = sum(1 for i in ids if details.get(i, {}).get(field))
        if covered < len(ids) * share:
            raise ValueError(f"'{field}' found for only {covered} of {len(ids)} soldiers. Keeping the old details.")
    _write_detail_files(directory, ids, details)
    return sum(1 for i in ids if details.get(i))


def realign_details(directory, ids):
    """After the list changes, move the existing details to their new files and drop
    those who are no longer listed, so every list file has a matching details file."""
    directory = Path(directory)
    if not directory.exists():
        return
    old = {}
    for file in directory.glob("*.json"):
        old.update(json.loads(file.read_text(encoding="utf-8")))
    _write_detail_files(directory, ids, old)


def _write_detail_files(directory, ids, details):
    directory = Path(directory)
    next_dir = directory.with_name(directory.name + ".next")
    shutil.rmtree(next_dir, ignore_errors=True)
    next_dir.mkdir(parents=True)
    for n in range(ceil(len(ids) / CHUNK_SIZE)):
        chunk = {i: details[i] for i in ids[n * CHUNK_SIZE : (n + 1) * CHUNK_SIZE] if details.get(i)}
        (next_dir / f"{n}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    shutil.rmtree(directory, ignore_errors=True)
    next_dir.rename(directory)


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
    if directory.exists():  # keep subfolders such as details/, which another step maintains
        for sub in (p for p in directory.iterdir() if p.is_dir()):
            shutil.copytree(sub, next_dir / sub.name)
    for n in range(ceil(len(items) / CHUNK_SIZE)):
        chunk = items[n * CHUNK_SIZE : (n + 1) * CHUNK_SIZE]
        (next_dir / f"{n}.json").write_text(json.dumps(chunk, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    manifest = {"count": len(items), "chunk": CHUNK_SIZE, "checked": today, "url": URL_TEMPLATE}
    (next_dir / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    shutil.rmtree(directory, ignore_errors=True)
    next_dir.rename(directory)

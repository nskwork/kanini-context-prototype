"""Structured copies of the sources, fetched once and saved; runs never use the internet.

    python -m kanini_context.ingest.v4.sources --fetch-ecfr            # eCFR XML of the CFR sections in the manifest
    python -m kanini_context.ingest.v4.sources --mcd LCD_ZIP ARTICLE_ZIP  # rows of the saved LCDs and articles

  - eCFR: the section's XML from the eCFR versioner API, on the date of the saved printed copy.
  - Medicare Coverage Database: the CMS download files (current_lcd.zip and current_article.zip, CSV inside). Only the
    rows of the documents in the manifest, at the saved version, are kept: the document row and its code tables.
  - Each file is saved under kanini_context/sources/raw/structured/<date>/ and recorded on the manifest entry as
    "structured": {file, url, sha256, fetched_at, format, version}.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "sources" / "raw"
MANIFEST = ROOT / "sources" / "manifest.json"
ECFR = "https://www.ecfr.gov/api/versioner/v1/full/{date}/title-42.xml?part=422&section={section}"
MCD_LCD = "https://downloads.cms.gov/medicare-coverage-database/downloads/exports/current_lcd.zip"
MCD_ART = "https://downloads.cms.gov/medicare-coverage-database/downloads/exports/current_article.zip"

ECFR_DATES = {"ecfr-42-422-568": "2026-11-09", "cfr-42-422-572": "2026-11-12"}   # the saved copies' dates

LCD_TABLES = ["lcd_x_hcpc_code", "lcd_x_hcpc_code_group", "lcd_x_contractor", "lcd_related_documents"]
ART_TABLES = ["article_x_hcpc_code", "article_x_hcpc_code_group", "article_x_icd10_covered",
              "article_x_icd10_covered_group", "article_x_icd10_noncovered", "article_x_icd10_noncovered_group",
              "article_x_bill_code", "article_x_revenue_code", "article_x_hcpc_modifier", "article_x_contractor",
              "article_related_documents"]


def load_manifest() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def save_manifest(m: list[dict]) -> None:
    MANIFEST.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def structured_path(sid: str) -> Path | None:
    """The saved structured copy of a source, or None."""
    e = next((x for x in load_manifest() if x["source_id"] == sid), None)
    s = (e or {}).get("structured")
    return RAW / s["file"] if s else None


def _record(m: list[dict], sid: str, rel: str, url: str, data: bytes, fmt: str, version: str | None) -> None:
    e = next(x for x in m if x["source_id"] == sid)
    e["structured"] = {"file": rel, "url": url, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data),
                       "fetched_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "format": fmt,
                       **({"version": version} if version else {})}


def fetch_ecfr(today: str) -> list[str]:
    import httpx
    m = load_manifest()
    out = []
    for sid, date in ECFR_DATES.items():
        e = next(x for x in m if x["source_id"] == sid)
        section = re.search(r"422\.\d+", e["title"]).group(0)
        url = ECFR.format(date=date, section=section)
        r = httpx.get(url, timeout=60, headers={"User-Agent": "kc-ingest"})
        r.raise_for_status()
        rel = f"structured/{today}/ecfr-42-{section}-{date}.xml"
        f = RAW / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(r.content)
        _record(m, sid, rel, url, r.content, "ecfr_xml", f"eCFR as of {date}")
        out.append(f"{sid}: {rel} ({len(r.content)} bytes)")
    save_manifest(m)
    return out


def _csv_rows(z: zipfile.ZipFile, inner: str, name: str, keep) -> list[dict]:
    csv.field_size_limit(10 ** 9)
    with zipfile.ZipFile(io.BytesIO(z.read(inner))) as zz:
        member = next(n for n in zz.namelist() if n.lower() == f"{name}.csv")
        text = zz.read(member).decode("utf-8", errors="replace")
    return [r for r in csv.DictReader(io.StringIO(text)) if keep(r)]


def extract_mcd(lcd_zip: Path, art_zip: Path, today: str) -> list[str]:
    m = load_manifest()
    out = []
    targets = []
    for e in m:
        mt = re.match(r"mcd-(lcd|article)-([la])(\d+)$", e["source_id"])
        ver = re.search(r"ver=(\d+)", e.get("url") or "")
        if mt and ver:
            targets.append((e["source_id"], mt.group(1), mt.group(3), ver.group(1)))
    for kind, zpath, inner, main, idc, verc, tables, url in (
            ("lcd", lcd_zip, "current_lcd_csv.zip", "lcd", "lcd_id", "lcd_version", LCD_TABLES, MCD_LCD),
            ("article", art_zip, "current_article_csv.zip", "article", "article_id", "article_version", ART_TABLES, MCD_ART)):
        mine = [t for t in targets if t[1] == kind]
        if not mine:
            continue
        with zipfile.ZipFile(zpath) as z:
            for sid, _, did, ver in mine:
                keep = lambda r, did=did, ver=ver: r.get(idc) == did and r.get(verc) == ver  # noqa: E731
                rows = _csv_rows(z, inner, main, keep)
                if not rows:
                    out.append(f"{sid}: version {ver} is not in the download (not saved)")
                    continue
                doc = {"source": url, "document": rows[0], "tables": {t: _csv_rows(z, inner, t, keep) for t in tables}}
                data = json.dumps(doc, indent=1, ensure_ascii=False).encode("utf-8")
                rel = f"structured/{today}/{sid}-v{ver}.json"
                f = RAW / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(data)
                _record(m, sid, rel, url, data, "mcd_csv_rows", ver)
                zsha = hashlib.sha256(Path(zpath).read_bytes()).hexdigest()
                next(x for x in m if x["source_id"] == sid)["structured"]["download_sha256"] = zsha
                out.append(f"{sid}: {rel} ({len(data)} bytes; {sum(len(v) for v in doc['tables'].values())} table rows)")
    save_manifest(m)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch-ecfr", action="store_true")
    ap.add_argument("--mcd", nargs=2, metavar=("LCD_ZIP", "ARTICLE_ZIP"))
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args(argv)
    if a.fetch_ecfr:
        print("\n".join(fetch_ecfr(a.date)))
    if a.mcd:
        print("\n".join(extract_mcd(Path(a.mcd[0]), Path(a.mcd[1]), a.date)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

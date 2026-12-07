"""A changed PDF whose cited text is the same is recorded as a check, not flagged (check_sources.py, payer_pdf and pdf).
Fixture PDFs built here; no network and no saved sources."""
from __future__ import annotations

import pytest

from kanini_context.sources import check_sources as cs
from kanini_context.sources.check_sources import Page
from test_check_sources import one, src


def make_pdf(pages: list[str], producer: str = "fixture") -> bytes:
    """A small valid PDF, one line of Helvetica text per page. A different producer changes the bytes, not the text."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for text in pages:
        body = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode("latin-1")
        objs.append(f"<< /Length {len(body)} >>\nstream\n{body.decode('latin-1')}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> "
                    f"/Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    objs.append(f"<< /Producer ({producer}) >>")
    out, offsets = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R /Info {len(objs)} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return out


SAVED = ["General information", "Prior authorization is required for J1439 Injectafer", "Page footer 2026"]


@pytest.fixture()
def saved(tmp_path, monkeypatch):
    """The saved copy of each source is a fixture PDF; the approved rules cite page 2 only."""
    raw = tmp_path / "raw"
    raw.mkdir()
    monkeypatch.setattr(cs, "RAW_DIR", raw)
    monkeypatch.setattr(cs, "cited_pages", lambda sid: [2])

    def put(sid, pages=SAVED):
        (raw / src(sid)["file"]).write_bytes(make_pdf(pages))
    return put


def test_fixture_pdf_reads_back():
    assert cs._pdf_pages_text(make_pdf(SAVED), [2]) == ["Prior authorization is required for J1439 Injectafer"]
    assert make_pdf(SAVED) != make_pdf(SAVED, producer="re-saved")


@pytest.mark.parametrize("sid", ["uhc-ma-pa-list", "cms-wiser-factsheet"])   # payer_pdf and pdf kinds
def test_new_bytes_same_cited_text_is_not_a_change(tmp_path, saved, sid):
    saved(sid)
    new = make_pdf(SAVED, producer="re-saved")
    r, m, w = one(sid, {src(sid)["url"]: Page(200, new, "application/pdf")}, incoming=tmp_path / "in")
    assert r.outcome == "changed_file_same_text" and w == 1
    assert not m.get("change_flags")
    c = m["checks"][-1]
    assert c["outcome"] == "changed_file_same_text" and c["sha256_seen"] == cs.sha(new) and c["ok"] is True
    assert m["sha256"] == src(sid)["sha256"]   # the saved, reviewed copy stays the reference


@pytest.mark.parametrize("sid", ["uhc-ma-pa-list", "cms-wiser-factsheet"])
def test_a_change_on_an_uncited_page_is_not_a_change(tmp_path, saved, sid):
    saved(sid)
    new = make_pdf([SAVED[0], SAVED[1], "Page footer 2027, new address"])
    r, m, _ = one(sid, {src(sid)["url"]: Page(200, new, "application/pdf")}, incoming=tmp_path / "in")
    assert r.outcome == "changed_file_same_text" and not m.get("change_flags")


@pytest.mark.parametrize("sid", ["uhc-ma-pa-list", "cms-wiser-factsheet"])
def test_cited_text_changed_is_flagged_as_today(tmp_path, saved, sid):
    saved(sid)
    new = make_pdf([SAVED[0], "Prior authorization is not required for J1439 Injectafer", SAVED[2]])
    r, m, _ = one(sid, {src(sid)["url"]: Page(200, new, "application/pdf")}, incoming=tmp_path / "in")
    assert r.outcome == "changed" and len(m["change_flags"]) == 1
    assert any("text differs on page(s) 2" in d for d in r.detail)


def test_missing_cited_page_is_flagged(tmp_path, saved):
    saved("cms-wiser-factsheet")
    new = make_pdf([SAVED[0]])
    r, m, _ = one("cms-wiser-factsheet", {src("cms-wiser-factsheet")["url"]: Page(200, new, "application/pdf")},
                  incoming=tmp_path / "in")
    assert r.outcome == "changed" and m["change_flags"]


def test_closed_code_list_compares_every_page(tmp_path, saved, monkeypatch):
    monkeypatch.setattr(cs, "cited_pages", lambda sid: None)
    saved("cms-dmepos-ppa-codes")
    new = make_pdf([SAVED[0], SAVED[1], "Page footer 2026 E0100"])   # a new code on an uncited page of a closed list
    r, m, _ = one("cms-dmepos-ppa-codes", {src("cms-dmepos-ppa-codes")["url"]: Page(200, new, "application/pdf")},
                  incoming=tmp_path / "in")
    assert r.outcome == "changed" and m["change_flags"]


def test_unreadable_new_file_is_flagged(tmp_path, saved):
    saved("cms-wiser-factsheet")
    r, m, _ = one("cms-wiser-factsheet", {src("cms-wiser-factsheet")["url"]: Page(200, b"%PDF-broken", "application/pdf")},
                  incoming=tmp_path / "in")
    assert r.outcome == "changed" and m["change_flags"]


def test_cited_pages_come_from_the_approved_rules():
    assert cs.cited_pages("uhc-ma-pa-list") == [1, 7, 15, 17, 19]
    assert cs.cited_pages("cms-dmepos-ppa-codes") is None   # a closed code list is read whole

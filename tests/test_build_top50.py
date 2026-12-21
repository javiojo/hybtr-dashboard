"""Unit tests for Top 50 ranking guards, homepage dates, and sitemap lastmod."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import build_top50  # noqa: E402


ZLC_SPIKE = {
    "symbol": "ZLC:CA",
    "name": "BMO Long Corporate Bond Index ETF",
    "fund_type": "Traditional",
    "ret1y": 904.2238,
    "ret3y": 5.0194,
    "price": 14.52,
    "low52": 1.4312,
}

MRNY_REAL = {
    "symbol": "MRNY",
    "name": "YieldMax MRNA Option Income Strategy ETF",
    "fund_type": "Traditional",
    "ret1y": 424.6035,
    "ret3y": 79.7866,
    "price": 37.44,
    "low52": 6.3555,
}

PALU_LEV = {
    "symbol": "PALU",
    "name": "Direxion Daily PANW Bull 2X ETF",
    "fund_type": "Leveraged",
    "ret1y": 363.8241,
    "ret3y": None,
    "price": 82.36,
    "low52": 9.7358,
}


def test_corrupt_spike_flags_zlc_not_mrny_or_leveraged():
    assert build_top50.is_corrupt_return_spike(ZLC_SPIKE) is True
    assert build_top50.is_corrupt_return_spike(MRNY_REAL) is False
    assert build_top50.is_corrupt_return_spike(PALU_LEV) is False


def test_top_n_excludes_corrupt_non_leveraged_spike():
    rows = build_top50.top_n([ZLC_SPIKE, MRNY_REAL, PALU_LEV], n=3)
    symbols = [r["symbol"] for r in rows]
    assert "ZLC:CA" not in symbols
    assert symbols[0] == "MRNY"


def test_format_date_strips_leading_zero():
    assert build_top50.format_date("2026-12-08") == "December 8, 2026"
    assert build_top50.format_date("2026-12-21") == "December 21, 2026"


def test_inject_index_updates_table_and_static_dates(tmp_path, monkeypatch):
    index = tmp_path / "index.html"
    index.write_text(
        '<div class="nav-meta" id="navMeta">Data: December 13, 2026</div>\n'
        "<!-- TOP50:START -->\nold\n<!-- TOP50:END -->\n"
        '<span class="footer-date" id="footerDate">Last updated: December 13, 2026</span>\n'
        "<h1>HYBTR: High-Yield ETFs Ranked by Total Return</h1>\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(build_top50, "INDEX", index)
    build_top50.inject_index("<tr><td>1</td></tr>", "2026-12-21")
    html = index.read_text(encoding="utf-8")
    assert "Data: December 21, 2026" in html
    assert "Last updated: December 21, 2026" in html
    assert "December 13, 2026" not in html
    assert "<tr><td>1</td></tr>" in html
    assert "HYBTR: High-Yield ETFs Ranked by Total Return" in html


def test_write_sitemap_adds_lastmod_and_omits_privacy(tmp_path, monkeypatch):
    sitemap = tmp_path / "sitemap.xml"
    monkeypatch.setattr(build_top50, "SITEMAP", sitemap)
    monkeypatch.setattr(
        build_top50,
        "page_date_modified",
        lambda name: {
            "high-yield-etfs-total-return.html": "2026-12-02",
            "yield-trap-etfs.html": "2026-12-21",
            "weekly-canadian-high-yield-etfs.html": "2026-12-21",
        }[name],
    )
    build_top50.write_sitemap("2026-12-21")
    xml = sitemap.read_text(encoding="utf-8")
    assert "<lastmod>2026-12-21</lastmod>" in xml
    assert "<lastmod>2026-12-02</lastmod>" in xml
    assert "privacy.html" not in xml
    assert xml.count("<url>") == 5
    assert xml.count("<lastmod>") == 5

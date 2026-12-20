"""Tests for search_engine.py — run with `pytest`."""

import re
import time

import pytest

import config
import search_engine


@pytest.fixture(autouse=True)
def clean_index():
    search_engine._INDEX.clear()
    yield
    search_engine._INDEX.clear()


# ---------------------------------------------------------------------------
# Pattern & context helpers
# ---------------------------------------------------------------------------

def test_build_pattern_escapes_query():
    pattern = search_engine.build_pattern("a+b", case_sensitive=False)
    assert pattern.search("xxA+byy")          # literal match, case-insensitive
    assert not pattern.search("aaab")          # '+' is not a regex quantifier


def test_build_pattern_case_sensitive():
    assert search_engine.build_pattern("Cat", True).search("Cat")
    assert not search_engine.build_pattern("Cat", True).search("cat")
    assert search_engine.build_pattern("Cat", False).search("cat")


def test_extract_context_marks_match_and_escapes():
    match = re.search("world", "hello <b>world</b> again")
    context = search_engine.extract_context("hello <b>world</b> again", match)
    assert "<mark>world</mark>" in context
    assert "&lt;b&gt;" in context            # HTML is escaped
    assert "<b>" not in context.replace("<mark>", "").replace("</mark>", "")


def test_extract_context_truncates():
    text = "x" * 500 + "needle" + "y" * 500
    match = re.search("needle", text)
    context = search_engine.extract_context(text, match)
    assert len(context) < len(text)
    assert "needle" in context


def test_highlight_snippet_marks_query_words():
    out = search_engine.highlight_snippet("Python is a great language", "great python")
    assert out.count("<mark>") == 2
    assert "<mark>Python</mark>" in out or "<mark>python</mark>" in out.lower()


def test_highlight_snippet_escapes_html():
    out = search_engine.highlight_snippet("<script>alert(1)</script>", "script")
    assert "<script>" not in out
    assert "&lt;" in out and "&gt;" in out


def test_url_host_strips_www():
    assert search_engine.url_host("https://www.example.com/path") == "example.com"
    assert search_engine.url_host("https://sub.example.com/") == "sub.example.com"
    assert search_engine.url_host("not a url") == ""


# ---------------------------------------------------------------------------
# Segment cache
# ---------------------------------------------------------------------------

def test_get_segments_caches_by_mtime(tmp_path):
    doc = tmp_path / "note.txt"
    doc.write_text("first line\nsecond line\n", encoding="utf-8")

    segments = search_engine.get_segments(str(doc), config.TYPE_TXT)
    assert [loc for loc, _, _ in segments] == ["Line 1", "Line 2"]
    key = (str(doc), config.TYPE_TXT)
    assert key in search_engine._INDEX

    # Same mtime -> cached list is returned untouched
    assert search_engine.get_segments(str(doc), config.TYPE_TXT) is segments

    # Newer mtime -> re-extracted
    doc.write_text("changed\n", encoding="utf-8")
    later = time.time() + 1
    import os
    os.utime(doc, (later, later))
    segments2 = search_engine.get_segments(str(doc), config.TYPE_TXT)
    assert segments2 != segments
    assert segments2[0][1] == "changed\n"


def test_get_segments_missing_file_returns_empty(tmp_path):
    assert search_engine.get_segments(str(tmp_path / "nope.txt"),
                                      config.TYPE_TXT) == []


# ---------------------------------------------------------------------------
# Local search & entry point
# ---------------------------------------------------------------------------

def test_search_local_finds_matches(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("hello world\nnothing here\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("world of worlds\n", encoding="utf-8")
    monkeypatch.setattr(config, "FORMATS", {
        config.FILTER_TXT: (str(tmp_path), ".txt", config.TYPE_TXT),
    })

    pattern = search_engine.build_pattern("world", case_sensitive=False)
    results = search_engine.search_local(pattern, config.FILTER_TXT, None)
    names = {r["file_name"] for r in results}
    assert names == {"a.txt", "b.txt"}
    assert all(r["file_type"] == "TXT" for r in results)
    assert all("<mark>world</mark>" in r["context"].lower() or "World" in r["context"]
               for r in results)


def test_search_local_respects_selected_paths(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("target\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("target\n", encoding="utf-8")
    monkeypatch.setattr(config, "FORMATS", {
        config.FILTER_TXT: (str(tmp_path), ".txt", config.TYPE_TXT),
    })
    pattern = search_engine.build_pattern("target", case_sensitive=False)
    from pathlib import Path
    only_a = Path(tmp_path / "a.txt").as_posix()
    results = search_engine.search_local(pattern, config.FILTER_TXT, {only_a})
    assert [r["file_name"] for r in results] == ["a.txt"]


def test_run_search_empty_query():
    results, error, _ = search_engine.run_search("   ", False, config.FILTER_ALL)
    assert results == []
    assert "empty" in error


def test_run_search_web_uses_query(monkeypatch):
    calls = []
    monkeypatch.setattr(search_engine, "search_web_pages",
                        lambda q: calls.append(q) or [])
    search_engine.run_search("flask docs", False, config.FILTER_WEB)
    assert calls == ["flask docs"]

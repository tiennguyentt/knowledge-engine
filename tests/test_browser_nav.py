"""Back/Forward, workspace views, and Worker 404s in a real browser."""

from __future__ import annotations

import os
import urllib.error
import urllib.request

import pytest

playwright = pytest.importorskip("playwright.sync_api")

STREAMLIT = (os.environ.get("KE_BASE_URL") or "http://127.0.0.1:8501").rstrip("/")
STLITE = (os.environ.get("KE_STLITE_URL") or "http://127.0.0.1:8787").rstrip("/")


def _up(url: str) -> bool:
    try:
        urllib.request.urlopen(url, timeout=2)
        return True
    except OSError:
        return False


def _journey(page, url: str, origin: str) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=180000)
    page.get_by_role("radio", name="Overview").wait_for(timeout=180000)
    page.get_by_role("radio", name="Debate").click()
    page.wait_for_timeout(800)
    assert "view=Debate" in page.url
    page.get_by_role("radio", name="Verify").click()
    page.wait_for_timeout(800)
    assert "view=Verify" in page.url
    page.go_back()
    page.wait_for_timeout(800)
    assert page.url.startswith(origin) and "view=Debate" in page.url
    page.go_forward()
    page.wait_for_timeout(800)
    assert page.url.startswith(origin) and "view=Verify" in page.url


def _run(url: str, origin: str, width: int, height: int) -> None:
    with playwright.sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        _journey(page, url, origin)
        browser.close()


@pytest.mark.skipif(not _up(STREAMLIT), reason="Streamlit is not running at KE_BASE_URL")
@pytest.mark.parametrize("width,height", ((1440, 900), (390, 844)))
def test_streamlit_back_forward_stay_in_the_app(width, height):
    _run(STREAMLIT, STREAMLIT, width, height)


@pytest.mark.skipif(not _up(STLITE), reason="stlite Worker is not running at KE_STLITE_URL")
@pytest.mark.parametrize("width,height", ((1440, 900), (390, 844)))
def test_stlite_back_forward_stay_on_the_worker_page(width, height):
    _run(STLITE + "/", STLITE, width, height)


@pytest.mark.skipif(not _up(STLITE), reason="stlite Worker is not running at KE_STLITE_URL")
def test_worker_doc_paths_are_not_found():
    for path in ("/prd.md", "/sad.md", "/hld.md", "/lld.md"):
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(STLITE + path, timeout=5)
        assert caught.value.code == 404

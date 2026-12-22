"""Navegação: o menu do celular leva a páginas que existem, e o layout aguenta tela grande."""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from support.http import get
from support.ui import assert_no_horizontal_scroll, open_page, wait_interactive

pytestmark = pytest.mark.flow


def test_mobile_menu_opens_and_closes(page: Page):
    open_page(page, "/eventos")
    wait_interactive(page)
    page.get_by_role("button", name="Menu", exact=True).click()
    close = page.get_by_role("button", name="Fechar menu")
    expect(close).to_be_visible()
    expect(page.get_by_role("link", name="Alertas de roubo")).to_be_visible()
    close.click()
    expect(close).to_be_hidden()


def test_no_menu_link_is_broken(page: Page):
    open_page(page, "/eventos")
    wait_interactive(page)
    page.get_by_role("button", name="Menu", exact=True).click()
    expect(page.get_by_role("button", name="Fechar menu")).to_be_visible()
    hrefs = page.get_by_role("banner").locator("a[href^='/']").evaluate_all("els => els.map(e => e.getAttribute('href'))")
    paths = sorted(set(hrefs))
    assert len(paths) > 20, f"menu com poucos links: {paths}"
    broken = {p: s for p in paths if (s := get(p).status_code) >= 400}
    assert not broken, f"links quebrados no menu: {broken}"


@pytest.mark.parametrize("path", ["/", "/eventos", "/clubes", "/mapa"])
def test_desktop_layout(page: Page, path: str):
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page(page, path)
    wait_interactive(page)
    assert_no_horizontal_scroll(page, path)

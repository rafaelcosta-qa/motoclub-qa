"""Diretório de clubes (/clubes) e página de um clube (/clubes/<slug>)."""
from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from support.ui import open_page, wait_interactive


class ClubDirectory:
    def __init__(self, page: Page):
        self.page = page
        self.search = page.get_by_placeholder("Buscar por nome ou cidade")
        self.counter = page.get_by_text(re.compile(r"^\d+ exibidos?$"))

    def open(self) -> "ClubDirectory":
        open_page(self.page, "/clubes")
        wait_interactive(self.page)
        return self

    def card(self, slug: str) -> Locator:
        return self.page.locator(f"main a[href='/clubes/{slug}']")


class ClubPage:
    def __init__(self, page: Page, slug: str):
        self.page, self.slug = page, slug

    def open(self, query: str = "") -> "ClubPage":
        open_page(self.page, f"/clubes/{self.slug}{query}")
        wait_interactive(self.page)
        return self

    def tab(self, name: str) -> Locator:
        return self.page.get_by_role("button", name=name, exact=True).first

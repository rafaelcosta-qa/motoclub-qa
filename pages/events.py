"""Agenda de eventos (/eventos)."""
from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from support.ui import open_page, wait_interactive


class EventsPage:
    def __init__(self, page: Page):
        self.page = page
        self.search = page.get_by_placeholder("Buscar evento, cidade")
        self.year = page.get_by_label("Filtrar por ano")
        self.state = page.get_by_label("Filtrar estado")
        self.counter = page.get_by_text(re.compile(r"^\d+ resultados? no radar$"))

    def open(self, query: str = "") -> "EventsPage":
        open_page(self.page, "/eventos" + query)
        wait_interactive(self.page)
        return self

    def total(self) -> int:
        return int(self.counter.inner_text().split()[0])

    def expect_total(self, n: int) -> None:
        expect(self.counter).to_have_text(re.compile(rf"^{n} resultados? no radar$"))

    def year_options(self) -> dict[str, int]:
        """{'2027': 274} — o próprio filtro diz quantos eventos cada ano tem."""
        texts = self.year.locator("option").all_inner_texts()
        return {m[1]: int(m[2]) for t in texts if (m := re.match(r"(\d{4}) · (\d+)", t.strip()))}

    def result_slugs(self) -> set[str]:
        hrefs = self.page.locator("main a[href^='/eventos/']").evaluate_all("els => els.map(e => e.getAttribute('href'))")
        return {h.split("/")[2].split("?")[0] for h in hrefs}

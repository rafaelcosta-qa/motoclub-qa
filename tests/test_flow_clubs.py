"""Jornada: achar um clube e navegar pela página dele.

As abas são o termômetro de hidratação (caso 1 dos estudos): numa página "morta" o HTML aparece perfeito e o clique
não faz nada. Por isso os testes clicam e conferem o estado depois, em vez de só procurar o botão na tela.
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

from pages.club import ClubDirectory, ClubPage
from support.http import get

pytestmark = pytest.mark.flow

TABS = {"Sobre o clube": "sobre", "Irmandade": "irmandade", "Mural & rolês": "mural"}


@pytest.fixture(scope="module")
def club() -> dict:
    """Um clube ativo de verdade: a página de clube provisório não tem mural nem irmandade."""
    clubs = [c for c in get("/api/mapa/pontos").json()["clubes"] if c.get("status") == "active"]
    assert clubs, "nenhum clube ativo no mapa"
    return sorted(clubs, key=lambda c: c["slug"])[0]


def test_find_club_by_name_and_open_it(page: Page, club):
    directory = ClubDirectory(page).open()
    directory.search.fill(club["name"])
    expect(directory.counter).to_have_text(re.compile(r"^[1-9] exibidos?$"))
    directory.card(club["slug"]).first.click()
    expect(page).to_have_url(re.compile(rf"/clubes/{re.escape(club['slug'])}"))
    expect(page.locator("h1").first).to_contain_text(club["name"], ignore_case=True)


def test_search_without_result_says_so(page: Page):
    directory = ClubDirectory(page).open()
    directory.search.fill("zzqqxx-nao-existe")
    expect(directory.counter).to_have_text("0 exibidos")
    expect(page.get_by_text("Nenhum clube encontrado")).to_be_visible()


def test_club_tabs_respond_to_click(page: Page, club):
    club_page = ClubPage(page, club["slug"]).open()
    for name, key in TABS.items():
        tab = club_page.tab(name)
        tab.click()
        expect(tab).to_have_attribute("aria-pressed", "true")
        expect(page).to_have_url(re.compile(rf"[?&]tab={key}"))


def test_tab_link_opens_on_that_tab(page: Page, club):
    club_page = ClubPage(page, club["slug"]).open("?tab=mural")
    expect(club_page.tab("Mural & rolês")).to_have_attribute("aria-pressed", "true")


def test_suite_does_not_count_as_a_visit(page: Page, club, write_guard):
    """Prova da trava de só leitura: a página tenta somar uma visita e a requisição não sai do navegador."""
    with page.expect_response("**/rpc/increment_club_view", timeout=15_000):
        ClubPage(page, club["slug"]).open()
    assert any("increment_club_view" in w for w in write_guard.blocked)

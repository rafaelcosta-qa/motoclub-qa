"""Jornada: achar um rolê. Buscar, filtrar, abrir o evento e mandar o link do filtro pra alguém.

O oráculo nunca é um número fixo (a agenda muda todo dia): cada teste compara duas fontes independentes do próprio
produto — o contador do filtro contra o total da lista, a tela contra a API do mapa.
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

from pages.events import EventsPage
from support.http import get

pytestmark = pytest.mark.flow


@pytest.fixture(scope="module")
def api_events() -> dict[str, dict]:
    events = {e["slug"]: e for e in get("/api/mapa/pontos").json()["eventos"]}
    assert events, "sem evento futuro no mapa para usar como referência"
    return events


def test_find_event_by_name_and_open_it(page: Page, api_events):
    slug, event = next(iter(api_events.items()))
    events = EventsPage(page).open()
    before = events.total()
    events.search.fill(event["title"])
    expect(page).to_have_url(re.compile(r"[?&]q="))
    result = page.locator(f"main a[href^='/eventos/{slug}']").first
    expect(result).to_be_visible()
    # O evento já podia estar na tela antes da busca: quem prova que filtrou é o contador mudar.
    expect(events.counter).not_to_have_text(re.compile(rf"^{before} "))
    assert events.total() < before, "a busca não filtrou nada"

    result.click()
    expect(page).to_have_url(re.compile(rf"/eventos/{re.escape(slug)}"))
    expect(page.locator("h1").first).to_contain_text(event["title"], ignore_case=True)


def test_year_filter_shows_the_number_it_promises(page: Page):
    events = EventsPage(page).open()
    year, promised = max(events.year_options().items(), key=lambda kv: kv[1])
    option = events.year.locator("option", has_text=year)
    events.year.select_option(option.get_attribute("value"))
    events.expect_total(promised)


def test_state_filter_only_shows_that_state(page: Page, api_events):
    uf = max({e["state"] for e in api_events.values()}, key=lambda s: sum(e["state"] == s for e in api_events.values()))
    events = EventsPage(page).open()
    before = events.total()
    events.state.select_option(uf)
    expect(page).to_have_url(re.compile(rf"estado={uf}"))
    expect(events.counter).not_to_have_text(re.compile(rf"^{before} "))
    shown = {s: api_events[s]["state"] for s in events.result_slugs() if s in api_events}
    assert shown, "nenhum resultado para conferir"
    assert set(shown.values()) == {uf}, f"evento de outro estado na lista: {shown}"


def test_filtered_link_opens_the_same_list_for_someone_else(page: Page, api_events):
    """O link com filtro é o que circula no grupo do WhatsApp: quem abre tem que ver a mesma lista."""
    events = EventsPage(page).open()
    year = max(events.year_options(), key=events.year_options().get)
    events.year.select_option(events.year.locator("option", has_text=year).get_attribute("value"))
    expect(page).to_have_url(re.compile(rf"ano={year}"))
    events.expect_total(events.year_options()[year])
    shared, total = page.url, events.total()

    page.goto("about:blank")
    page.goto(shared, wait_until="domcontentloaded")
    events.expect_total(total)
    expect(events.year).to_have_value(year)


def test_search_without_result_offers_a_way_out(page: Page):
    events = EventsPage(page).open()
    before = events.total()
    events.search.fill("zzqqxx-nao-existe")
    expect(page.get_by_text("Nenhum evento encontrado")).to_be_visible()
    page.get_by_role("link", name="Limpar filtros").click()
    events.expect_total(before)

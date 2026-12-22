"""Jornada: usar o mapa. Parte contra o dado real, parte com a API respondida pelo teste.

Responder a API localmente (page.route) serve para o que produção não deixa provocar: servidor fora do ar e
cadastro malicioso.
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from pages.map import DATABASE_API, MapPage

pytestmark = pytest.mark.flow

LAYERS = {"Clubes": "clubes", "Lojas": "lojas", "Oficinas": "oficinas", "Bares": "bares"}
BRASILIA = {"lat": -15.7801, "lng": -47.9292, "city": "Brasília", "state": "DF"}


def test_panel_counts_match_the_api(page: Page):
    with page.expect_response("**/api/mapa/pontos*") as info:
        mapa = MapPage(page).open()
    data = info.value.json()
    for label, key in LAYERS.items():
        expect(mapa.layer(label)).to_have_count(1)
        assert mapa.layer_count(label) == len(data[key]), f"painel e API discordam em {label}"


def test_hiding_and_showing_layers(page: Page):
    mapa = MapPage(page).open()
    expect(mapa.markers.first).to_be_attached()
    mapa.hide_all.click()
    expect(mapa.markers).to_have_count(0)
    mapa.layer("Clubes").click()
    expect(mapa.markers.first).to_be_attached()


def test_event_window_narrows_the_list(page: Page):
    mapa = MapPage(page).open()
    everything = mapa.layer_count("Eventos")
    page.get_by_role("button", name="30 dias", exact=True).click()
    expect(mapa.layer("Eventos")).not_to_have_text(str(everything))
    assert mapa.layer_count("Eventos") < everything


def test_map_falls_back_to_the_database_when_the_api_fails(page: Page):
    """Só a rota agregada caiu: a tela consulta o banco direto e o visitante não percebe."""
    mapa = MapPage(page)
    mapa.mock_points(status=500)
    mapa.open()
    expect(mapa.markers.first).to_be_attached()
    assert mapa.layer_count("Clubes") > 0


@pytest.mark.xfail(reason="achado A8: com o banco fora do ar o mapa diz que não há pontos", strict=True)
def test_total_outage_is_explained_to_the_user(page: Page):
    """Caiu tudo: em vez de um mapa vazio que parece "não tem nada aqui", a tela diz que não carregou."""
    mapa = MapPage(page)
    mapa.mock_points(status=500)
    page.route(DATABASE_API, lambda route: route.abort())
    mapa.open()
    expect(page.get_by_text("Não deu pra carregar o mapa")).to_be_visible()
    expect(mapa.reload).to_be_visible()


def test_club_name_with_html_is_shown_as_text(page: Page):
    """O balão do Leaflet é HTML montado à mão. Nome de clube é digitado pelo usuário: tem que aparecer como texto."""
    name = "<b id=qa-html>Clube QA</b>"
    mapa = MapPage(page)
    mapa.mock_points(clubes=[{"id": "qa", "name": name, "slug": "qa", "status": "active", "logo_url": None, **BRASILIA}])
    mapa.open()
    mapa.hide_all.click()
    mapa.layer("Clubes").click()
    mapa.panel_toggle.click()
    expect(mapa.markers).to_have_count(1)
    mapa.markers.first.click()
    expect(page.get_by_text(name).first).to_be_visible()
    expect(page.locator("#qa-html")).to_have_count(0)

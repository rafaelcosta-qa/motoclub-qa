"""Acessibilidade automática com axe-core (WCAG 2 A e AA).

Regra: nenhum problema crítico, e nenhum tipo novo de problema sério. O que já era conhecido fica em KNOWN, com o número
do achado — a dívida é visível e não cresce. Verificação automática não pega tudo: é o piso, não o teto.
"""
from __future__ import annotations

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page

from support.ui import open_page, wait_interactive

pytestmark = pytest.mark.a11y

PAGES = ["/", "/eventos", "/clubes", "/mapa", "/login", "/cadastro", "/noticias", "/reportar-roubo"]
KNOWN = {
    "color-contrast": "A5",      # laranja da marca sobre fundo claro, texto pequeno
    "aria-command-name": "A6",   # pinos do Leaflet sem nome para leitor de tela
}


@pytest.mark.parametrize("path", PAGES)
def test_no_critical_or_new_violation(page: Page, path: str):
    open_page(page, path)
    wait_interactive(page)
    found = Axe().run(page, options={"runOnly": ["wcag2a", "wcag2aa"]}).response["violations"]
    bad = [f"{v['id']} ({v['impact']}, {len(v['nodes'])}x): {v['help']} — ex.: {v['nodes'][0]['target']}"
           for v in found if v["impact"] == "critical" or v["id"] not in KNOWN]
    assert not bad, f"{path}:\n" + "\n".join(bad)

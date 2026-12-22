"""Mapa (/mapa): Leaflet + todas as camadas vindas de /api/mapa/pontos."""
from __future__ import annotations

import json
import re

from playwright.sync_api import Locator, Page, Route

from support.ui import open_page, wait_interactive

POINTS_API = "**/api/mapa/pontos*"
DATABASE_API = "**/rest/v1/**"
# A tela só aceita a resposta com todas as camadas; faltou uma, ela descarta e consulta o banco direto (plano B).
LAYER_KEYS = ("clubes", "sedes", "lojas", "oficinas", "postos", "borracharias", "bases", "eventos", "memoriais", "bares",
              "guinchos", "concessionarias", "tattoo", "pedagios", "prestadores", "lavarapidos", "barbearias", "adegas")


class MapPage:
    def __init__(self, page: Page):
        self.page = page
        self.markers = page.locator(".leaflet-marker-icon")
        self.hide_all = page.get_by_role("button", name="Desativar todos")
        # botão que recolhe o painel: só mostra quantas camadas estão ligadas. No celular o painel cobre o mapa.
        self.panel_toggle = page.get_by_role("button", name=re.compile(r"^\d+$")).first
        self.reload = page.get_by_role("button", name="Recarregar")

    def open(self) -> "MapPage":
        with self.page.expect_response(POINTS_API):
            open_page(self.page, "/mapa")
        wait_interactive(self.page)
        return self

    def layer(self, label: str) -> Locator:
        """Botão da camada no painel: 'Clubes 204'. Os balões de agrupamento do mapa também são botões, por isso o painel."""
        return self.page.locator("button:not(.leaflet-container *)").filter(has_text=re.compile(rf"^{label}\s*\d+$"))

    def layer_count(self, label: str) -> int:
        return int(re.search(r"(\d+)$", self.layer(label).inner_text().strip())[1])

    def mock_points(self, status: int = 200, **layers: list[dict]) -> None:
        """Responde a API do mapa localmente: dado controlado, sem depender do que há em produção."""
        def handler(route: Route) -> None:
            route.fulfill(status=status, content_type="application/json", body=json.dumps({k: layers.get(k, []) for k in LAYER_KEYS}))
        self.page.route(POINTS_API, handler)

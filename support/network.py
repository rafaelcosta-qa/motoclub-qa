"""Controle e medição de imagens.

Testes de jornada trocam toda imagem por um pixel: eles verificam comportamento, e não podem depender de quantos
brasões o navegador ainda está baixando (achado A7). O peso das imagens tem o próprio teste, test_performance.py.
"""
from __future__ import annotations

import base64

from playwright.sync_api import BrowserContext, Page, Response, Route

PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")


def light_images(context: BrowserContext) -> None:
    def handle(route: Route) -> None:
        if route.request.resource_type == "image":
            route.fulfill(status=200, content_type="image/gif", body=PIXEL)
        else:
            route.fallback()
    context.route("**/*", handle)


class ImageMeter:
    """Soma o que o servidor declara (Content-Length) de cada imagem que a página pede, sem esperar baixar tudo."""

    def __init__(self, page: Page):
        self.sizes: dict[str, int] = {}
        page.on("response", self._add)

    def _add(self, response: Response) -> None:
        if response.request.resource_type == "image":
            self.sizes[response.url] = int(response.headers.get("content-length") or 0)

    @property
    def total_mb(self) -> float:
        return sum(self.sizes.values()) / 1024 / 1024

    def heaviest(self, n: int = 3) -> str:
        top = sorted(self.sizes.items(), key=lambda kv: -kv[1])[:n]
        return ", ".join(f"{size / 1024 / 1024:.1f} MB {url.rsplit('/', 1)[-1][:40]}" for url, size in top)

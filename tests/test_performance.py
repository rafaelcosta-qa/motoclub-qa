"""Orçamento de peso: quanto de imagem o celular baixa só para abrir a página.

Não é preciosismo. As imagens disputam a conexão com o JavaScript da próxima página: com dezenas de brasões em tamanho
original na fila, o visitante toca num evento, os dados chegam em 0,2 s e a tela fica em "Carregando..." (achado A7).
"""
from __future__ import annotations

import pytest
from playwright.sync_api import Page

from support.network import ImageMeter
from support.ui import open_page, wait_interactive

pytestmark = pytest.mark.perf

BUDGET_MB = 3.0


@pytest.mark.xfail(reason="achado A7: brasões e flyers servidos no tamanho original", strict=True)
@pytest.mark.parametrize("path", ["/eventos", "/clubes", "/noticias"])
def test_image_weight_on_first_screen(page: Page, path: str):
    meter = ImageMeter(page)
    open_page(page, path)
    wait_interactive(page)
    page.wait_for_timeout(8_000)  # sem rolar a tela: só o que a página pede sozinha
    print(f"{path}: {len(meter.sizes)} imagens, {meter.total_mb:.1f} MB — {meter.heaviest()}")
    assert meter.total_mb <= BUDGET_MB, (
        f"{path}: {meter.total_mb:.1f} MB em {len(meter.sizes)} imagens (limite {BUDGET_MB} MB). "
        f"Maiores: {meter.heaviest()}")

"""Ajudantes de tela compartilhados pelos testes."""
from __future__ import annotations

from playwright.sync_api import Page, Response
from playwright.sync_api import TimeoutError as PlaywrightTimeout


def open_page(page: Page, path: str, *, expect_status_below: int = 400) -> Response | None:
    resp = page.goto(path, wait_until="domcontentloaded")
    assert resp is not None, f"{path}: sem resposta"
    assert resp.status < expect_status_below, f"{path}: HTTP {resp.status}"
    return resp


def horizontal_overflow(page: Page) -> int:
    """Quantos px a página passa da largura da tela (no celular a página não pode rolar pro lado)."""
    return page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")


def assert_no_horizontal_scroll(page: Page, path: str = "") -> None:
    over = horizontal_overflow(page)
    if over > 2:
        culprit = page.evaluate(
            """() => { const w = window.innerWidth; const els = [...document.querySelectorAll('body *')]
                 .filter(e => { const r = e.getBoundingClientRect(); return r.right > w + 2 && r.width > 0 && getComputedStyle(e).position !== 'fixed'; })
                 .map(e => (e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).slice(0, 3).join('.') : '')).slice(0, 90));
                 return els.slice(-3); }"""
        )
        raise AssertionError(f"{path}: página rola {over}px pro lado no celular — elementos: {culprit}")


def wait_interactive(page: Page, timeout: int = 20_000) -> None:
    """Espera o React ligar os eventos em TODOS os botões da página.

    Página não hidratada tem aparência perfeita e nenhum botão responde (caso 1 dos estudos). O React marca cada
    elemento que ele controla com uma chave `__reactProps$...`; sem ela, o botão é só desenho. É mais rápido e mais
    preciso que esperar a rede acalmar, e quando falha diz qual botão ficou morto.
    """
    dead = """() => [...document.querySelectorAll('button')]
                 .filter(b => !Object.keys(b).some(k => k.startsWith('__reactProps')))"""
    try:
        page.wait_for_function(f"() => document.querySelector('button') && ({dead})().length === 0", timeout=timeout)
    except PlaywrightTimeout:
        names = page.evaluate(f"() => ({dead})().map(b => b.innerText || b.ariaLabel).slice(0, 5)")
        raise AssertionError(f"{page.url}: botões sem evento do React: {names}") from None


def wait_settled(page: Page, timeout: int = 5_000) -> None:
    """React ligado e mais uma folga para as buscas que cada componente faz depois de montar (erro tardio aparece aqui).

    A folga tem teto: página com muita imagem nunca "acalma" (achado A7), e isso não é motivo para reprovar o smoke.
    """
    wait_interactive(page)
    try:
        page.wait_for_load_state("networkidle", timeout=timeout)
    except Exception:
        pass

"""Jornada: entrar, começar um cadastro, comentar. Vai até a porta e não passa: a suíte não cria conta em produção."""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect

from support.http import sample
from support.ui import open_page, wait_interactive

pytestmark = pytest.mark.flow


@pytest.mark.parametrize("path", ["/login", "/esqueci-senha"])
def test_mobile_keyboard_does_not_change_credentials(page: Page, path: str):
    """Caso 6: o teclado do celular punha maiúscula na primeira letra da senha, e o campo mascarado escondia."""
    open_page(page, path)
    fields = page.locator("input[type=email], input[type=password]")
    expect(fields.first).to_be_visible()
    for field in fields.all():
        expect(field).to_have_attribute("autocapitalize", "none")
        expect(field).to_have_attribute("autocorrect", "off")
        expect(field).to_have_attribute("autocomplete", re.compile(r"^(email|username|current-password)$"))


def test_show_password_button(page: Page):
    open_page(page, "/login")
    wait_interactive(page)
    field = page.get_by_placeholder("••••••••")
    expect(field).to_have_attribute("type", "password")
    page.get_by_role("button", name="Mostrar senha").click()
    expect(field).to_have_attribute("type", "text")
    page.get_by_role("button", name="Esconder senha").click()
    expect(field).to_have_attribute("type", "password")


def test_empty_login_never_reaches_the_server(page: Page, write_guard):
    open_page(page, "/login")
    wait_interactive(page)
    page.get_by_role("button", name="Entrar", exact=True).click()
    assert page.locator("input[type=email]").evaluate("e => e.validity.valueMissing")
    assert not [w for w in write_guard.blocked if "/auth/" in w], "login vazio chamou o servidor"


def test_signup_asks_the_club_name_before_moving_on(page: Page, write_guard):
    open_page(page, "/cadastro")
    wait_interactive(page)
    page.get_by_role("button", name="Quero cadastrar meu motoclube").click()
    expect(page.get_by_role("heading", name="O CLUBE")).to_be_visible()
    page.get_by_role("button", name="Próximo").click()
    expect(page.get_by_role("heading", name="O CLUBE")).to_be_visible()
    page.get_by_role("button", name="Voltar").click()
    expect(page.get_by_role("button", name="Quero entrar num clube")).to_be_visible()
    assert not write_guard.blocked, f"o cadastro tentou gravar antes da hora: {write_guard.blocked}"


def test_theft_report_requires_the_bike_data(page: Page, write_guard):
    """Quem teve a moto roubada está nervoso e no celular: faltou campo, a tela segura no passo 1."""
    open_page(page, "/reportar-roubo")
    wait_interactive(page)
    page.get_by_role("button", name="Próximo").click()
    expect(page.get_by_text("Passo 1 de 3")).to_be_visible()
    assert not write_guard.blocked


def test_comment_invitation_brings_the_visitor_back(page: Page):
    articles = sample("/noticias")
    if not articles:
        pytest.skip("sitemap sem notícias")
    open_page(page, articles[0])
    expect(page.get_by_text("Entre na sua conta pra comentar")).to_be_visible()
    login = page.locator("main a[href^='/login']").first
    expect(login).to_have_attribute("href", re.compile(r"%2Fnoticias%2F"))

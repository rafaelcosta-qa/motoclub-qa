"""Trava de só leitura: nenhuma escrita sai do navegador durante os testes.

A suíte roda contra produção. Abrir a página de um clube, por exemplo, soma uma visita no contador — sem a trava,
o próprio teste inflaria o número que o dono do clube vê. Aqui qualquer método que não seja de leitura é respondido
localmente e anotado, então "só leitura" é garantido pelo código, não por disciplina de quem escreve o teste.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from playwright.sync_api import BrowserContext, Route

READ_METHODS = {"GET", "HEAD", "OPTIONS"}


@dataclass
class WriteGuard:
    blocked: list[str] = field(default_factory=list)

    def handle(self, route: Route) -> None:
        request = route.request
        if request.method in READ_METHODS:
            route.fallback()
            return
        self.blocked.append(f"{request.method} {request.url}")
        route.fulfill(status=200, content_type="application/json", body="null")

    def install(self, context: BrowserContext) -> None:
        context.route("**/*", self.handle)

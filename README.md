# motoclub-qa

[![QA em produção](../../actions/workflows/qa.yml/badge.svg)](../../actions/workflows/qa.yml)

Suíte de testes automatizados do **[MotoClub Brasil](https://motoclub.run)** — plataforma para motociclistas e moto clubes
(clubes, eventos, mapa, alertas de moto roubada) que eu idealizei, construí e testo. Roda **contra produção**, toda
semana, sem nenhuma chave de acesso: só olha o site como um visitante, um robô de busca ou o WhatsApp olhariam.

> **English summary.** Automated QA suite (Python, pytest, Playwright) for a real production platform I built.
> Mobile-first user journeys with Page Objects, network-failure simulation, accessibility (axe-core), image-weight budget,
> share-preview checks that inspect JPEG markers the way WhatsApp's crawler does, access control and map data integrity.
> Read-only by construction, runs weekly on GitHub Actions against production.
> [Architecture and trade-offs](docs/arquitetura.md) explains every choice, what was rejected and what it costs.
> [Case studies](docs/estudos-de-caso.md) document real silent bugs — no error, no log — and how they were found.

Autor: **Rafael Cardoso** — SDET / QA Lead · [LinkedIn](https://www.linkedin.com/in/rafael-cardoso-da-costa/)

---

## Comece por aqui

| Se você quer ver... | Vá para |
|---|---|
| **Por que** cada escolha técnica foi feita, com o que foi descartado e o preço | [Arquitetura e decisões](docs/arquitetura.md) |
| Como eu investigo um bug que não dá erro | [Estudos de caso](docs/estudos-de-caso.md) |
| Um teste de jornada com Page Object | [`test_flow_events.py`](tests/test_flow_events.py) + [`pages/events.py`](pages/events.py) |
| Simulação de falha de rede | [`test_flow_map.py`](tests/test_flow_map.py) |
| Como a suíte roda em produção sem gravar nada | [`support/readonly.py`](support/readonly.py) |

## O que é testado

| Arquivo | O quê | Por quê |
|---|---|---|
| [`test_flow_events.py`](tests/test_flow_events.py) | Buscar, filtrar, abrir evento, compartilhar o link do filtro | É o motivo nº 1 de alguém abrir o site; o filtro tem que entregar o número que promete |
| [`test_flow_clubs.py`](tests/test_flow_clubs.py) | Achar um clube e trocar de aba | Clicar e conferir pega página que parece certa mas está "morta" ([caso 1](docs/estudos-de-caso.md)) |
| [`test_flow_map.py`](tests/test_flow_map.py) | Camadas, janela de datas, API fora do ar, nome de clube com HTML | Falha e dado malicioso não dá para provocar em produção: a rede é simulada |
| [`test_flow_account.py`](tests/test_flow_account.py) | Login, começo do cadastro, alerta de roubo, convite para comentar | Vai até a porta e para: não cria conta em produção |
| [`test_flow_navigation.py`](tests/test_flow_navigation.py) | Menu do celular sem link quebrado, layout em tela grande | Link de menu quebrado ninguém relata, só vai embora |
| [`test_public_pages.py`](tests/test_public_pages.py) | ~40 páginas abrem no **celular (375px)**, sem erro de JavaScript e sem rolar pro lado | A maioria dos motociclistas usa o celular |
| [`test_accessibility.py`](tests/test_accessibility.py) | axe-core, WCAG 2 A/AA | Zero problema crítico, e a dívida conhecida não cresce |
| [`test_performance.py`](tests/test_performance.py) | Peso das imagens na primeira tela | Imagem pesada trava a próxima página no 4G |
| [`test_share_preview.py`](tests/test_share_preview.py) | A `og:image` como o crawler do WhatsApp vê, byte a byte | O WhatsApp descarta o card **em silêncio** ([caso 2](docs/estudos-de-caso.md)) |
| [`test_access_control.py`](tests/test_access_control.py) | Área logada, rotas internas e filtro de robôs | Barrar o WhatsApp por engano mata o preview; liberar raspador entrega o conteúdo |
| [`test_map_api.py`](tests/test_map_api.py) | Todo pino perto da própria cidade (IBGE), sem pilha de pinos | Coordenada errada não dá erro: o pino só aparece no lugar errado ([caso 7](docs/estudos-de-caso.md)) |

## Princípios

- **Só leitura por construção.** Toda escrita é interceptada no navegador, e um teste prova que a trava funciona.
- **Celular primeiro.** Todo teste de tela roda em 375x812 com toque, salvo os de tela grande.
- **Nada de número fixo.** O esperado vem de outra fonte do próprio produto, do `sitemap.xml` ou do IBGE.
- **Erro de JavaScript reprova o teste,** mesmo que a tela "pareça" certa.
- **Achado conhecido não deixa o CI vermelho, mas também não some:** vira `xfail` com número e motivo
  ([lista](docs/estudos-de-caso.md#achados-desta-suíte)).
- **Evidência na falha:** screenshot e trace do Playwright; relatório HTML sempre.

O raciocínio completo de cada um está em [Arquitetura e decisões](docs/arquitetura.md).

## Como rodar

```bash
python -m venv .venv && . .venv/bin/activate   # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
pytest --html=report/index.html --self-contained-html
```

Por tipo: `pytest -m api` (segundos, sem navegador), `-m flow`, `-m smoke`, `-m a11y`, `-m perf`.
Ver o navegador: `pytest -m flow --headed --slowmo 400`. Outro ambiente: `QA_BASE_URL=https://staging.exemplo pytest`.

## Stack

Python 3.12 · pytest · Playwright · axe-core · requests · Pillow · pytest-html · GitHub Actions

# Arquitetura e o porquê das escolhas

Duas arquiteturas aqui: a do **produto** ([motoclub.run](https://motoclub.run)), que explica *o que* precisa ser testado, e a da
**suíte**, que explica *como*. Cada decisão traz o problema que a motivou, o que foi descartado e o preço pago.

- [O produto](#o-produto)
- [Decisões do produto](#decisões-do-produto)
- [A suíte](#a-suíte)
- [Decisões da suíte](#decisões-da-suíte)
- [O que esta suíte não cobre](#o-que-esta-suíte-não-cobre)

---

## O produto

```mermaid
flowchart LR
    V[Visitante] --> P
    L[Usuário logado] --> P
    B[WhatsApp, Google,<br/>robôs] --> P

    subgraph Vercel
        P{{proxy.ts<br/>quem é você?}}
        P -->|visitante| ISR[Página em cache<br/>5 min]
        P -->|logado| DYN[Página dinâmica<br/>por usuário]
        P -->|robô de preview| LITE[HTML enxuto<br/>só com as meta tags]
        P -->|raspador| X[403]
        API[Rotas /api]
    end

    subgraph Supabase
        DB[(PostgreSQL + RLS)]
        AUTH[Auth]
        ST[Storage]
    end

    ISR --> DB
    DYN --> DB
    DYN --> AUTH
    LITE --> DB
    API --> DB
    API --> ST
    L -. consulta direta,<br/>limitada pela RLS .-> DB
    GH[GitHub Actions<br/>tarefas agendadas] --> API
```

| Camada | Escolha |
|---|---|
| Aplicação | Next.js 16 (App Router), React, Tailwind |
| Dados | Supabase: PostgreSQL, autenticação e arquivos |
| Mapa | Leaflet + OpenStreetMap |
| Hospedagem | Vercel, deploy a cada push |
| Tarefas agendadas | GitHub Actions chamando rotas protegidas |

## Decisões do produto

### P1. Um framework só, em vez de front-end e API separados

**Problema.** Uma pessoa constrói, opera e testa tudo. **Escolha.** Next.js com as rotas de API no mesmo projeto.
**Descartado.** API própria em outro serviço: dois deploys, dois ambientes e contratos para manter em sincronia.
**Preço.** Fico preso ao comportamento do framework, e ele já cobrou: um recurso de loading quebrou a interatividade do
site inteiro sem dar erro ([caso 1](estudos-de-caso.md)).

### P2. A permissão mora no banco, não na tela

**Problema.** O navegador consulta o banco direto; esconder um botão não protege nada. **Escolha.** Row Level Security do
PostgreSQL: cada tabela diz quem lê e quem grava. **Descartado.** Checar permissão só no servidor da aplicação: basta esquecer
uma rota. **Preço.** Regra que bloqueia uma alteração **não devolve erro**, devolve "0 linhas alteradas" — e a tela dizia
"SALVO!". Por isso toda gravação confere quantas linhas mudaram, e todo teste de permissão usa sessão real
([técnica](estudos-de-caso.md#técnica-que-atravessa-vários-casos-testar-com-sessão-real-nunca-com-a-chave-de-serviço)).

### P3. Duas versões da mesma página: em cache para o visitante, dinâmica para quem tem conta

**Problema.** Toda visita montava a página do zero. Em outubro de 2026 isso estourou o limite de processamento do plano de
hospedagem e o portal saiu do ar. **Escolha.** Visitante recebe a página em cache de 5 minutos; quem está logado recebe a versão
dinâmica, no mesmo endereço. **Descartado.** Só aumentar o plano (pagaria para repetir trabalho) e pôr tudo em cache (o dono do
clube não veria a própria alteração). **Preço.** Texto relativo ao relógio ("há 12 min") passa a divergir entre o servidor e o
navegador ([achado A4](estudos-de-caso.md#achados-desta-suíte)).

### P4. HTML próprio para robô de preview

**Problema.** O WhatsApp desiste do card se a página demora ou se a imagem não é exatamente a declarada, e não avisa ninguém.
**Escolha.** Robô de preview recebe cerca de 2 KB só com as meta tags, e a imagem é normalizada no servidor. **Descartado.** Gerar a
imagem no navegador de quem cadastra: falhava calado ([caso 2](estudos-de-caso.md)). **Preço.** Um caminho a mais, que
nenhum humano vê quebrar. É por isso que ele tem teste próprio.

### P5. O mapa pede tudo de uma vez, com plano B

**Problema.** 18 camadas eram 18 consultas a cada abertura do mapa. **Escolha.** Uma rota agregada em cache de 1 minuto; se ela
falha, a tela consulta o banco direto. **Preço.** Dois caminhos para o mesmo dado: os testes derrubam a rota de propósito para
provar que o segundo funciona.

---

## A suíte

```mermaid
flowchart TB
    subgraph tests["tests/ — o que é verdade"]
        F[test_flow_*<br/>jornadas]
        S[test_public_pages<br/>smoke]
        A[test_accessibility<br/>test_performance]
        H[test_share_preview<br/>test_access_control<br/>test_map_api]
    end
    subgraph pages["pages/ — onde fica na tela"]
        PO[EventsPage · ClubPage · MapPage]
    end
    subgraph support["support/ — como"]
        RO[readonly: trava de escrita]
        NET[network: imagens]
        GEO[geo · jpeg · http · ui]
    end
    F --> PO --> GEO
    S --> GEO
    A --> NET
    H --> GEO
    F & S & A --> RO
    RO --> W[(motoclub.run)]
    H --> W
```

A base é larga em HTTP (segundos, estável) e estreita em navegador (lento, só onde o comportamento depende dele):

| Tipo | Marca | Navegador? | Responde |
|---|---|---|---|
| Contrato e segurança | `api` | não | A resposta está certa? Quem não deve entrar fica de fora? |
| Smoke | `smoke` | sim | Abre no celular sem erro de JavaScript? |
| Jornada | `flow` | sim | A pessoa consegue fazer o que veio fazer? |
| Acessibilidade | `a11y` | sim | Dá para usar com leitor de tela? |
| Peso | `perf` | sim | Quanto o celular baixa? |

## Decisões da suíte

### S1. Python, pytest e Playwright

**Por quê.** Playwright espera o elemento ficar pronto sozinho, intercepta a rede e guarda o trace da falha: as três
coisas que mais pesam contra um site real. Python e pytest porque as verificações não são só de tela: ler marcador de JPEG
byte a byte e calcular distância no mapa ficam simples. **Descartado.** Cypress (roda dentro da página, limita múltiplas origens) e
Selenium (interceptar rede e esperar exigiriam código próprio). **Preço.** O produto é TypeScript, então a suíte não reaproveita os
tipos dele. Aceitável: ela testa de fora, como o usuário.

### S2. Contra produção, e só leitura por construção

**Problema.** Os piores bugs só existiam em produção: regra de banco nunca versionada, cache, robô do WhatsApp.
**Escolha.** Rodar no site de verdade, com uma [trava](../support/readonly.py) que intercepta toda requisição de escrita no
navegador. **Por que não bastava ter cuidado.** Abrir a página de um clube já soma uma visita: sem a trava, a suíte inflaria o número
que o dono do clube vê. Um [teste](../tests/test_flow_clubs.py) prova que a trava segura. **Preço.** Criar conta, publicar e comentar
ficam de fora daqui.

### S3. O oráculo é outra fonte do produto, nunca um número fixo

**Problema.** A agenda muda todo dia; `assert total == 281` quebra amanhã. **Escolha.** Comparar duas fontes independentes: o filtro
diz "2027 · 274" e a lista tem que mostrar 274; os eventos filtrados por MG na tela têm que ser de MG na API; o pino do clube
tem que estar perto da cidade segundo o IBGE. **Preço.** Se as duas fontes errarem juntas, o teste não vê.

### S4. Esperar o React, não o relógio

**Problema.** Página que não hidratou tem aparência perfeita e botão morto. Esperar "a rede acalmar" levava até 30 segundos e
não provava nada. **Escolha.** [`wait_interactive`](../support/ui.py) confere se o React ligou os eventos em todos os botões; se
não ligou, a falha diz quais. **Preço.** Depende de um detalhe interno do React; se mudar, muda em um lugar só.

### S5. Page Object só onde há jornada

**Por quê.** Seletor repetido em cinco testes quebra em cinco lugares. Eventos, clube e mapa têm Page Object; login e cadastro são
usados uma vez e ficam no próprio teste. Os objetos sabem *onde* as coisas estão; quem decide o que é certo é o teste.

### S6. Simular a rede só para o que produção não deixa provocar

API fora do ar, banco fora do ar, nome de clube com HTML dentro. No resto, dado real. Teste todo simulado passa com o
site quebrado.

### S7. Achado conhecido é `xfail` com número

**Problema.** CI vermelho por motivo velho esconde motivo novo. Aconteceu aqui ([caso 7](estudos-de-caso.md)).
**Escolha.** Problema conhecido vira `xfail` com o número do achado; com `strict=True`, quando alguém corrige o teste reprova até
a marca sair. **Preço.** Exige disciplina: toda marca precisa apontar para a lista de achados.

### S8. Quatro trabalhos em paralelo no CI

Cada tipo de teste é um trabalho separado. O resultado sai mais rápido e o nome do que ficou vermelho já diz a categoria.
Uma vez por semana e a cada push: suficiente para avisar, sem pesar num site com usuários.

---

## O que esta suíte não cobre

Dizer o que falta também é parte do trabalho:

- **Escrita e permissões com sessão real** (criar clube, aprovar membro, publicar evento): precisam da chave de serviço do banco e
  ficam no repositório privado do produto.
- **Safari / iOS.** Só Chromium com tamanho e toque de celular. Não é o mesmo que um iPhone.
- **Carga.** Rodar carga contra produção prejudicaria quem usa.
- **Acessibilidade manual.** O axe-core acha parte dos problemas; navegação com leitor de tela de verdade continua sendo humana.

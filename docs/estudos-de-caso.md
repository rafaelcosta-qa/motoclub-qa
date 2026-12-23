# Estudos de caso — bugs reais do MotoClub Brasil

Bugs encontrados em produção no [motoclub.run](https://motoclub.run), uma plataforma que eu idealizei, construí e testo sozinho.
O ponto em comum: **nenhum deles gerava erro nem log.** A tela parecia certa, o servidor respondia 200,
e o usuário simplesmente não conseguia fazer o que queria.

Todos os casos abaixo já estão corrigidos. Falhas de segurança estão descritas no nível do conceito,
sem detalhe que sirva de receita.

---

## 1. O site inteiro parecia funcionar, mas nenhum botão respondia

**Sintoma.** Relatos intermitentes de "botão não clica" e "fica em CARREGANDO". A página estava visualmente perfeita.
Por várias sessões o problema foi atribuído à ferramenta de preview, porque não reproduzia de forma óbvia.

**Investigação.** Duas hipóteses testadas e **falsificadas** em produção (cache e revalidação, com `Cache-Control`
conferido a cada tentativa). A causa real apareceu quebrando algo de propósito: removendo os arquivos de loading da
rota, o build passou a apontar o mecanismo.

**Causa raiz.** Cada `loading.tsx` do Next.js cria um limite de Suspense implícito. Nessa versão, a troca de
streaming nunca completava: o HTML ficava preso num `<div hidden>` estático e **nenhum evento do React estava
ligado** a nada. Aparência 100% correta, interatividade zero.

**Correção.** Remoção dos 22 `loading.tsx` e Suspense explícito onde ele era de fato necessário. Isso ainda revelou
um erro real que o Suspense implícito escondia.

**O que ficou.** A suíte reprova qualquer página com erro de JavaScript, mesmo que a tela "pareça" certa.

---

## 2. O link no WhatsApp às vezes vinha com imagem grande, às vezes sem

**Sintoma.** Ao compartilhar um evento, o card do WhatsApp ora saía grande, ora pequeno, ora sem imagem.
Duas correções anteriores atacaram o sintoma e o problema voltou.

**Investigação.** Medi em vez de teorizar: baixei a `og:image` de um evento que falhava e comparei com as meta tags.
A imagem real era **1279x1600 (vertical), com perfil ICC**; as meta tags declaravam **1200x630**.

**Causa raiz.** O recorte 1200x630 era gerado por canvas **no navegador** de quem cadastrava o evento. Quando essa etapa
falhava (calada), a página apontava para a foto original — e o crawler do WhatsApp descarta em silêncio a imagem
que não bate com o declarado.

**Correção.** A imagem passou a ser normalizada no servidor: 1200x630 exatos, JPEG **baseline**, sem ICC nem EXIF,
cabeçalho JFIF e `Content-Length`. Verificado byte a byte em produção.

**O que ficou.** [`tests/test_share_preview.py`](../tests/test_share_preview.py) abre a página como o crawler do
WhatsApp e inspeciona os marcadores do JPEG ([`support/jpeg.py`](../support/jpeg.py)): progressive, ICC,
tamanho real contra o declarado e tipo servido contra o declarado.

---

## 3. Qualquer usuário conseguia se promover a administrador

**Sintoma.** Nenhum. Foi achado de forma proativa, ao revisar como um novo admin seria cadastrado.

**Causa raiz.** Duas falhas que só são graves juntas:
1. a regra de segurança do banco que deixa o usuário editar o próprio perfil validava **qual linha** ele editava,
   mas não **quais valores** ele gravava — incluindo o campo de administrador;
2. várias rotas do servidor confiavam nesse campo da tabela, e não na permissão assinada dentro do token de login.

**Correção.** Defesa em profundidade: um gatilho no banco que impede o usuário comum de alterar esse campo, e todas as
rotas administrativas passaram a checar só a permissão do token, que o cliente não consegue alterar.
Testado com conta descartável, antes e depois.

**Lição.** Duas fontes de verdade para a mesma permissão sempre acabam divergindo. Quando a fonte errada é editável
pelo usuário, a divergência deixa de ser bug de tela e vira escalação de privilégio.

---

## 4. A regra de segurança que só existia em produção

**Sintoma.** Numa varredura com 10 contas de teste, um diretor de sede conseguia cadastrar membro na sede de outro.

**Investigação.** As migrations do repositório estavam corretas. Consultando as políticas **reais** do banco de
produção (`pg_policies`), apareceu uma política que **nunca tinha sido versionada**, aplicada direto no banco em
algum momento, que liberava a inserção para qualquer usuário logado.

**Por que demorou a aparecer.** Os testes anteriores sempre usavam contas que tinham motivo legítimo de passar
(presidente, diretor da própria sede). Ninguém tinha testado com um **estranho sem vínculo nenhum**.

**Lição.** O repositório não é a fonte de verdade do que está em produção. E todo teste de permissão precisa do
caso negativo: a pessoa que **não** deveria conseguir.

---

## 5. "Esqueci minha senha" nunca tinha funcionado

**Sintoma.** Achado testando outra funcionalidade: o link de recuperação de senha, recém-gerado, sempre caía em
"Link inválido ou expirado". Quem não usava login do Google e esquecia a senha ficava fora da conta para sempre.

**Causa raiz.** A biblioteca de autenticação usada no navegador não processava sozinha o token que vem no `#hash` do
link de recuperação. Nenhum evento disparava, nenhuma sessão era criada, nenhum erro aparecia.

**Correção.** Leitura explícita do hash e criação da sessão. Validado com link real em produção.

---

## 6. "Senha incorreta" com a senha certa, só no celular

**Sintoma.** Um usuário recebeu uma senha temporária e jurava digitar certo. Testada direto na API, a senha funcionava.

**Causa raiz.** Os campos de e-mail e senha não desligavam a capitalização automática do teclado. No Android, a
primeira letra da senha virava maiúscula — e o usuário nunca vê, porque o campo é mascarado.

**Correção.** `autoCapitalize="none"`, `autoCorrect="off"` e `autoComplete` corretos em todos os campos de
credencial, mais normalização do e-mail antes do login.

**Lição.** "Senha errada" relatada por usuário não é evidência de senha errada. É por isso que a suíte roda
**no tamanho de um celular** por padrão.

---

## 7. Cinco clubes no meio do oceano — e o teste que viu, mas ninguém leu

**Sintoma.** Brasões de moto clubes boiando no Atlântico, no mapa público. O de Manaus estava na Venezuela, a 1.353 km de casa.

**Investigação.** Em vez de corrigir os que apareciam na tela, comparei **todas** as coordenadas do banco com a cidade que
cada cadastro informa (municípios do IBGE). Apareceram 5 clubes no mar ou fora do país e mais 4 cadastros na cidade errada. O registro
de auditoria fechou o diagnóstico: posições gravadas com 1 segundo de diferença entre elas.

**Causa raiz.** O mapa do painel administrativo salvava a posição no instante em que o pino era solto. Quem arrastava o mapa e
pegava um pino sem querer movia um clube por mil quilômetros, sem perceber e sem confirmação.

**Correção.** Soltar o pino agora pergunta "Mover X por 1.176 km? Ainda não foi salvo", com desfazer.

**O que a suíte fez de errado.** Duas coisas, e valem mais que o bug:
1. O teste perguntava "está dentro do Brasil?" usando um retângulo em volta do país. **Metade do retângulo é oceano.** Dos 5
   clubes, ele acusou 1. Agora pergunta "está perto da própria cidade?".
2. Esse 1 ficou vermelho no CI por **semanas**, junto com outro teste que reprovava por uma regra rígida demais (clube sem
   endereço cai no centro da cidade, e isso é legítimo). Alarme que toca sempre vira ruído.

**Lição.** Um CI vermelho que ninguém lê é igual a não ter teste. Falso positivo não é incômodo, é defeito.

---

## Técnica que atravessa vários casos: testar com sessão real, nunca com a chave de serviço

Em várias telas, o usuário clicava em salvar, via "SALVO!", e nada era gravado. O banco devolvia sucesso com
**0 linhas alteradas**, que é o comportamento normal quando a regra de segurança bloqueia uma atualização.

Testar com a chave de serviço do banco nunca acharia isso, porque ela ignora as regras de segurança. Os testes de
permissão do projeto (no repositório privado) criam contas descartáveis e abrem uma **sessão real** para cada uma,
sem senha, exatamente como o navegador do usuário faria. Cada teste cobre quem deve conseguir **e** quem não deve,
e apaga tudo no fim.

---

## Achados desta suíte

Na primeira execução contra produção (28/10/2026), a suíte encontrou 4 problemas que ninguém tinha relatado (A1 a A4). As
jornadas e as verificações de acessibilidade e peso, de 22/12/2026, trouxeram os demais. Ficam marcados como
`xfail` com motivo: o CI continua verde, o problema fica documentado, e quando for corrigido o teste avisa para
tirar a marca.

| # | Achado | Teste |
|---|---|---|
| A1 | Página de clube não declara `og:image`: o link vai pro WhatsApp sem imagem, mesmo quando o clube tem brasão | `test_share_preview.py` |
| A2 | Evento sem foto: as meta tags declaram `image/jpeg`, o servidor entrega PNG | `test_share_preview.py` |
| A3 | Oficinas e postos de uma importação regional caíram todos na mesma coordenada (centro da cidade): 7 e 9 pinos empilhados | `test_map_api.py` |
| A4 | Home e Notícias disparam erro de hidratação do React (#418) de forma **intermitente**. ✅ **Notícias corrigida em 22/12/2026**; a home segue em observação | `test_public_pages.py` |
| A5 | Texto pequeno no laranja da marca sem contraste suficiente (WCAG AA) | `test_accessibility.py` |
| A6 | Pinos do mapa sem nome para leitor de tela | `test_accessibility.py` |
| A7 | ✅ **Corrigido em 22/12/2026.** Brasões e flyers servidos no tamanho original: a lista de clubes baixava **47 MB** no celular, hoje baixa 2,9 MB | `test_performance.py` |
| A8 | ✅ **Corrigido em 22/12/2026.** Com o banco fora do ar, o mapa dizia "Nenhum ponto no mapa ainda" em vez de avisar que não carregou | `test_flow_map.py` |

Corrigido no mesmo dia: o botão de mostrar a senha, no login, não tinha nome para leitor de tela (crítico no axe-core).

**O A7 apareceu disfarçado de teste instável.** Um clique em cada oito num evento não abria a página: ficava em "Carregando...".
A saída fácil era aumentar o tempo de espera. Registrando as requisições, a causa apareceu: os dados chegavam em 0,2 s, mas o JavaScript
da página seguinte esperava na fila, atrás de dezenas de imagens. O teste não era instável; o site era lento para quem toca
rápido. As jornadas passaram a trocar imagem por um pixel, e o peso ganhou um teste próprio, com limite de 3 MB.

Medindo a correção apareceu a causa maior: imagem sem carregamento sob demanda vira pré-carga, e o link do menu traz junto a
pré-carga da página de destino. Os 83 brasões da agenda baixavam em **qualquer** página do site. Com isso resolvido, o limite
de 3 MB deixou de ser uma falha conhecida e passou a barrar a volta do problema.

**O A4 enganou uma vez — e a lição ficou.** Ele foi marcado como `xfail(strict=True)`. Horas depois a home passou a
abrir sem erro, o teste saiu como XPASS e eu tirei a marca achando que o problema tinha sido resolvido por uma mudança
de cache publicada no mesmo dia. Na primeira execução no GitHub Actions, de outra máquina e outro horário, o erro
voltou na home e apareceu também em Notícias.

A causa em Notícias é clássica: a página mostra "há 12min" calculado na hora de montar o HTML; com o HTML agora em
cache por alguns minutos, o navegador recalcula "há 15min", o texto não bate e o React acusa a divergência. O erro
depende de **quanto tempo** o HTML ficou em cache, por isso vai e volta.

Ficou `xfail(strict=False)`: num bug intermitente, um teste que passa não prova correção. Só sai a marca depois de
corrigir a causa e ver o teste passar em várias execuções seguidas.

**Como o intermitente virou falha certa.** Em vez de esperar o cache envelhecer, o teste adianta o relógio do navegador em 3 e 30 horas.
Notícias passou a falhar em **todas** as execuções, a causa ficou provada, e a correção também: o mesmo teste passou nas mesmas
condições. A home passou limpa nesse teste, então o erro que já apareceu nela tem outra causa, e a marca continua lá.

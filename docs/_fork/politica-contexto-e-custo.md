# Política de contexto e custo — Hermes/DeepSeek (aplicada ao Orc)

> Origem: `~/git/mms/mms/docs/_fork/politica-contexto-e-custo.md`. Vale para
> sessões neste repo. Motivo: o histórico é reenviado a cada turno; em sessão
> longa, a maior parte do que se paga é **gestão**, não trabalho.
>
> Números medidos em 29/11/2026, `deepseek-flash` (DeepSeek-V4.1-Flash-1017),
> janela 1M. Régua reproduzível: `scripts/ctx_audit.py`.

## Régua do payload (medida, não estimada)

O hook antigo somava `LENGTH(content)` de todas as mensagens e dividia por 3,5.
Medição por replay do prefixo real contra `usage.prompt_tokens` da API, em 3
sessões (99 chamadas):

| grandeza | medido | observação |
|---|---|---|
| divisor `content` (só texto) | **2,0–2,06** chars/token | mediana das 3 sessões |
| divisor `content + tool_calls` | **2,5** chars/token | erro 4,5–6,3% em sessão com ferramenta; até +33% em sessão só de código/texto (conservador) |
| régua antiga `chars/3.5` | **subestima 41–43%** | mediana por chamada |
| overhead fixo (system prompt + schemas) | **16,6k** (CLI, 1 chamada), **17,9k** e **22,1k** (subagentes) | medido por diferença |
| último turno da sessão S1 | hook 37.799 t × real **74.616 t** | fator 2,0 |
| `content` × `api_content` | 969k × **510k** chars (S3) | o request leva a versão podada |

Consequências:

1. A régua é `(Σ LENGTH(api_content) + Σ LENGTH(tool_calls)) / 2,5 + overhead`.
   Um divisor por tipo de mensagem (tool/2,0 + texto/3,1) foi testado e erra
   mais (14–23%) que o divisor único — por isso o único. Ele é conservador:
   nunca subestima; superestima onde o texto é código/inglês.
2. `tool_calls` pesa: ignorá-lo (como o hook antigo fazia) derruba a estimativa.
3. O overhead não é desprezível: em turno curto ele é 60–90% do payload.
4. Mensagens compactadas (`active=0`) ficam fora da conta — como ficam fora do
   request. A soma deixa de ser "acumulada" e passa a ser o prefixo efetivo.
5. O request leva `api_content` quando existe (versão podada/truncada); somar
   `content` cru pode **superestimar** — na sessão S3, 969k chars armazenados
   contra 510k enviados. Os dois erros do hook antigo, medidos: −41 a −43% em
   S1/S2 e +49% em S3 (277k estimado × 187k médio real).

## Limiares

| nível | payload | ação obrigatória |
|---|---|---|
| ok | < 300 mil | seguir |
| ATENÇÃO | 300–600 mil | checkpoint no repo + mms; propor `/compress` |
| CRÍTICO | > 600 mil | encerrar a sessão e reabrir do checkpoint |

Justificativa (ver "Dumb zone" abaixo): **não há queda de acerto até 917 mil
tokens** nesta bateria. O limiar não protege contra degradação — protege contra
custo e contra a perda de trabalho quando a janela aperta. 300 mil é o maior
nível testado com a bateria completa (16 células) sem falha; 600 mil é o nível
em que um turno sem cache custa US$ 0,09 e ainda resta metade da janela.

## Dumb zone (60 células medidas)

6 tarefas de referência (2 código, 2 análise, 2 síntese) + 2 de estresse
(contagem e localização ordinal), correção automática (testes executados, formato
exato, schema, contagem de violações). Enchimento com texto real desta
instalação (PT-BR, código, JSON de ferramenta), agulhas em 20%/50%/80% de
profundidade.

| contexto | células | acerto | violações de instrução | precisou repetir |
|---|---|---|---|---|
| ~30k | 16 | 14 | 3 | 4 |
| ~100k | 10 | 9 | 2 | 3 |
| ~200k | 10 | 9 | 2 | 3 |
| ~300k | 16 | 15 | 2 | 3 |
| ~600k | 4 | 4 | 0 | 0 |
| ~900k | 4 | 4 | 0 | 0 |

Leitura:

- **Não existe "dumb zone" no intervalo 30k–917k** para estas tarefas: a curva é
  plana. As falhas são de tarefa, não de contexto: a contagem de seções erra por
  1 em **todos** os níveis (37→36, 102→101, 201→200, 301→300), e um JSON com
  `thinking` ligado saiu com preâmbulo a 30k e limpo a 300k.
- Retrieval de agulha a 20% de profundidade em 900 mil tokens: acerto.
- Instrução composta (4 linhas, ordem alfabética, ≤12 palavras, 4 termos, sem
  ponto final): acerto em 30k/300k/600k/900k.
- Portanto o gatilho é de **orçamento**, não de qualidade. Quem quiser refazer:
  `python3 scripts/ctx_audit.py dumbzone`.

## Custo (tabela vigente, 29/11/2026, USD/1M tokens)

`deepseek-flash`: cache hit 0,003 (fora de pico) / 0,006 (pico); cache miss
0,15 / 0,30; saída 0,60 / 1,20. Pico = 01–04 e 06–10 UTC, seg–sex.

| payload do turno | 1 turno 100% miss | 1 turno 90% cache hit |
|---|---|---|
| 30k | US$ 0,0045 | US$ 0,0007 |
| 100k | US$ 0,0150 | US$ 0,0018 |
| 300k | US$ 0,0450 | US$ 0,0054 |
| 600k | US$ 0,0900 | US$ 0,0108 |
| 900k | US$ 0,1350 | US$ 0,0162 |

Sessões reais (mediana de 7 dias): US$ 0,0068/turno numa sessão de 341 chamadas
(prompt médio 194k) e US$ 0,0236/turno numa de 112 chamadas (prompt médio 107k).
O volume é dominado por cache hit (93M tokens a 0,003/M = US$ 0,28); a conta é
dominada por miss + saída.

## Regras que reduzem custo na origem

1. **Delegar o pesado.** Subagente tem contexto isolado; volta só o resumo.
2. **Achado vai para o repo, não para o contexto.** Commit + uma linha.
3. **Não despejar saída de ferramenta** — filtrar no comando (`--json`, `grep`, `head`).
4. **Resposta curta por padrão.** Tabela e número, não narrativa.
5. **Sem releitura.** Se já li nesta sessão, uso o que li; para conferir, `grep` dirigido.
6. **Checkpoint** em `docs/_fork/` + `mms` antes de sessão nova.
7. **Compressão é decisão de custo, não de qualidade** — a medição não achou
   degradação até 917k. Comprimir cedo só se o objetivo for reduzir a conta.

## Hook (`~/.hermes/agent-hooks/context_budget.py`)

- mede `(content + tool_calls)` das mensagens **ativas** e divide por 2,5;
- soma o overhead da sessão: calibrado na 1ª chamada real (usa
  `session_model_usage`) e memorizado; padrão 18k;
- nunca reporta menos que a média real por chamada (`(miss+hit)/chamadas`);
- avisa em 300k (ATENÇÃO) e 600k (CRÍTICO), com throttle de 600 s por sessão e
  reaviso imediato na mudança de nível;
- falha sempre aberta: erro → `{}`, o turno segue;
- testado por `python3 ~/.hermes/agent-hooks/context_budget_test.py` (10 casos:
  limiares, `tool_calls`, compactação, calibração, throttle, falha aberta);
- variáveis: `CTX_BUDGET_CPT`, `CTX_BUDGET_OVERHEAD`, `CTX_BUDGET_ATENCAO`,
  `CTX_BUDGET_CRITICO`, `CTX_BUDGET_THROTTLE`.

## Medição reproduzível

```bash
cd ~/git/orc/orc
python3 scripts/ctx_audit.py divisor --sessions 2      # tokens reais por chamada
python3 scripts/ctx_audit.py cost --days 7             # gasto por sessão e por turno
python3 scripts/ctx_audit.py dumbzone                  # bateria 6 tarefas x 4 níveis
python3 scripts/ctx_audit.py dumbzone --levels 600000,900000 \
        --tasks A1,B2,S3,C2                            # borda
```

`divisor` reconstrói o prefixo de cada chamada a partir do `state.db` e lê
`usage.prompt_tokens` da API — o custo do replay é baixo porque o prefixo é
cacheado. `cost` só lê `session_model_usage` e aplica a tabela vigente.

## Nota do Orc

O projeto **não** tem `scripts/ops/session_cost.py` (isso é do mms). Para o Orc, o
número vem do próprio Hermes ao fim de cada turno ou de `ctx_audit.py cost`.

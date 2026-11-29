# PRD — Orc[hestrator] como projeto de 1ª linha

Status: proposta. Aguarda revisão de Claudio. Não substitui `docs/PRD.md` (requisitos de produto);
este documento trata do Orc como **frente de trabalho** sob o mesmo método dos demais projetos
(spec antes, gate depois, decisão em arquivo).

Origem: contrato da frente C, `docs/_fork/orquestracao-2026-11-28/03-contrato-orc-evolucao.md`
(28/nov/2026). Medições: 29/nov/2026, leitura somente-leitura do banco de produção
(`cfnarede.dev:~/.local/share/orc/tasks.db`, Orc 2.2.1, health 200).

## 1. Propósito

O Orc guarda o estado do trabalho de N frentes e M projetos: itens, hierarquia, dependências,
gates e quem está trabalhando no quê. O produto está em produção e cobre o essencial; o que falta
não é capacidade, é **vocabulário e consequência**: o board não distingue trabalho vivo de
trabalho fantasma, e nenhuma transição exige prova.

Esta evolução (Orc-001) dá ao Orc o mínimo para ser cliente e testemunha do processo:
hierarquia explícita, evidência por transição, gates G0–G6 transportados do DAIA, sprint/slice
como recorte verificável, regra de higiene e o ponto de entrada do humano.

## 2. Problema medido

29/nov/2026, 313 itens, último update 25/nov 17:11 UTC.

| Medida | Valor |
|---|---|
| Itens por estado | queue 185 · done 103 · work 17 · blocked 4 · cancelled 2 · review 2 · archived 0 |
| Itens abertos (não terminais) | 208 |
| Abertos sem update há >7 dias | 192 (**92,3%**) |
| Abertos sem update há >30 dias | 145 (69,7%) |
| Abertos pela regra do código (queue >8d, work >4d) | 188 (90,4%) |
| Idade média de item aberto | 36,1 dias (máx. 59,5) |
| Em `work` sem update há >7 dias | 16 de 17 (13 há >30 dias; o mais velho, 51,8) |
| Abertos sem nenhuma nota | 172 de 208 (82,7%) |
| Terminais sem nenhuma nota | 59 de 105 |
| `item_type` vazio | 245 de 313 (78,3%); `task` 62, `epic` 6 |
| Itens sem tag de workspace | 169 de 313 (54%) |
| Elegíveis a arquivamento (done >30d) | 71; arquivados 0 |
| Claims ativos · sessões registradas | 0 · 0 |
| Configuração de gate (`ORC_CONFIG`) | ausente — nenhum note schema carregado |

Consequências diretas:

1. **Sem hierarquia declarada**, o board tem 27 raízes e 6 itens a profundidade 4, mas nenhuma
   regra de que tipo pode ser filho de quê. É uma árvore sem gramática.
2. **Sem gate**, toda transição é auto-declarada. Com `ORC_CONFIG` ausente, `check_gate` devolve
   `can_advance: True` para qualquer item: o único portão real hoje é dependência satisfeita.
3. **Sem evidência canônica**, 109 notas em 82 itens usam 15 chaves livres
   (`execution-state`, `g0-aprovado`, `estado-real`, `done-handoff`, `gate-red`…). O mesmo tipo de
   prova recebe nomes diferentes, então nenhuma consulta consegue exigir ou auditar.
4. **Sem higiene executada**, 71 itens concluídos há mais de 30 dias seguem poluindo o board e
   nenhum foi arquivado; 192 abertos intocados há mais de uma semana seguem contando como trabalho.

## 3. O que o Orc resolve que o Plane não resolve

O Plane é o backlog **empresarial e compartilhado**: o que a organização assumiu, com dono, prazo e
rastreabilidade institucional. O Orc é o estado de **execução** de quem trabalha: o item que um
agente pegou agora, o que está bloqueado por dependência, que prova existe para a transição, quem
mais está no mesmo item.

| Dimensão | Plane | Orc |
|---|---|---|
| Unidade | issue do projeto corporativo | item de execução com tipo, fase e evidência |
| Acesso | pessoas do time, via navegador e SSO corporativo | agentes via MCP, humano via UI, mesma base |
| Regra de avanço | workflow configurado por board, discreto | máquina de estados com gate de nota e dependência |
| Identidade | usuário humano | `agent_id` por requisição, presença e claim |
| Prova | comentário e anexo | nota com chave canônica que a transição exige |
| Custo de leitura por agente | página HTML/JSON grande | payload compacto (`get_next_item`, `get_context compact`) |
| Histórico de trabalho vivo | comentários e menções | claims, heartbeats, stack de execução |

## 4. Por que os dois existem sem duplicar backlog

Regra de fronteira, uma só:

> Um item só existe no Orc quando foi **assumido para execução** e decomposto em tarefa. O Plane
> continua dono do item corporativo; o Orc guarda a execução e aponta de volta.

Implementação da fronteira (hoje parcial, alvo da Orc-001 e seguinte):

- Vínculo por `sistema_origem` + `external_id` nas propriedades do item, nunca cópia de título e
  descrição como fonte de verdade;
- um item do Plane pode ter **N itens de execução** no Orc (decomposição), e nenhum item de
  execução pode existir sem origem declarada ou justificativa registrada (`origem: local`);
- fechar no Orc não fecha no Plane: o encerramento corporativo é ato humano no Plane;
- o Orc não mantém roadmap, épico corporativo nem portfólio de produto — isso é Plane.

Consequência aceita: dois sistemas, uma direção de sincronização (Plane → Orc no intake,
Orc → Plane só como referência de status). Sem sincronização bidirecional automática na v1.

**Estado do Plane hoje (medido 28/nov):** `plane.cfnarede.dev` responde 200 com TLS válido, mas
serve Docmost; não há instância Plane funcional. A fronteira acima é desenho, não integração em
operação — o vínculo por `external_id` é requisito, a ponte é trabalho posterior.

## 5. Papéis

| Papel | Quem hoje | O que faz | O que o Orc guarda |
|---|---|---|---|
| Decisão | Claudio | aprova recorte, prioridade, merge; responde gate | notas de aprovação com as palavras dele |
| Coordenação | T'Pol | escreve contrato, decompõe, cobra, verifica, apresenta | itens de épico/sprint, claim de coordenação, triagem de stale |
| Execução | Zero, Trip (OpenCode) | implementa a task, anota prova, transita | claim, notas de gate, commits referenciados |
| Cliente | agente de outra frente | lê estado, abre item, pede contexto | presença, leitura e intake |
| Espaço operacional | Orca | worktree, sessão, terminal | nada — o Orc não orquestra processo de agente |

O Orc não decide prioridade, não executa agente e não substitui memória (mms). Ele é o estado
compartilhado que os quatro papéis leem e sobre o qual escrevem com prova.

## 6. Escopo desta evolução

`Orc-001` (spec em `.specs/features/001-workspace-epico-sprint/spec.md`) entrega sete decisões:
hierarquia de cinco tipos, papéis e identidade, evidência por transição, gates G0–G6 como
note schema, sprint/slice, higiene por staleness e ponto de entrada do humano.

Rodadas: (1) spec e medição — este pacote; (2) consumibilidade por agente sem persona;
(3) implementação, incluindo a execução da higiene medida aqui; (4) aceite por T'Pol.

## 7. Métricas de sucesso

- [ ] `stale_ratio` de itens abertos ≤ 20% em 30 dias após a rodada 3 (hoje 92,3%).
- [ ] 0 itens abertos sem nota de evidência (hoje 172 de 208).
- [ ] 100% das transições `queue→work`, `work→review`, `review→done` recusadas sem as chaves
      canônicas (hoje 0%: nenhum schema carregado).
- [ ] 71 itens concluídos >30d arquivados com 0 linhas apagadas.
- [ ] 0 itens em `work` sem update há mais de 4 dias (hoje 17).
- [ ] Todo item criado declara tipo e origem (`workspace` + `sistema_origem`/`external_id` ou
      `origem: local`).

## 8. Não-objetivos

| Item | Motivo |
|---|---|
| Substituir o Plane | fronteira da §4; portfólio corporativo não é escopo |
| Orquestrar processos de agente | o Orca é o espaço operacional; o Orc é estado |
| Guardar memória ou decisões em prosa | isso é o mms; o Orc guarda estrutura e prova |
| Sincronização bidirecional com o Plane | complexidade sem dor medida; vínculo por id basta |
| Reescrever o schema para hierarquia de 6 níveis | workspace é configuração de tags, não nó |
| UI de autoria completa | a UI entra no ponto de aprovação e leitura (Orc-001 §HUM) |

## 9. Questões em aberto

1. **Destino do `plane.cfnarede.dev`**: restaurar Plane ou reapontar? Enquanto não houver instância,
   o vínculo `external_id` fica especificado e não exercitado. Decisão de Claudio.
2. **Teto de WIP**: `work` chegou a 17 itens com 16 parados. A spec trata stale, não impõe teto de
   WIP por workspace. Entra como regra dura (recusar `start` acima do teto) ou só como relatório?
3. **Aprovação humana sem conta**: hoje há `users` e RBAC, mas 0 sessões web em uso. A aprovação
   de gate exige usuário autenticado ou aceita token de coordenador? Decisão de Claudio.
4. **Item fantasma**: arquivar é barato; cancelar é irreversível na prática (reopen existe). A
   regra da §higiene propõe triagem obrigatória do stale aberto, não cancelamento automático.

## 10. História

- 28/nov/2026 — contrato da frente C; papéis e fronteira Plane×Orc definidos em checkpoint.
- 29/nov/2026 — medição do board de produção e primeira versão deste PRD, de `STATE.md` e da
  Orc-001. Nenhum item do board alterado; toda leitura em `mode=ro`.

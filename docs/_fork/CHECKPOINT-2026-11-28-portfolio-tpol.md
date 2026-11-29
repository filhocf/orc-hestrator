# Checkpoint — 28/nov/2026 — T’Pol como gerente de portfólio

Sessão de definição do modelo de trabalho, não de implementação no Orc.

## Decisões

- **Papéis**: Claudio decide; T’Pol coordena, prospecta, verifica; Orc = estado
  pessoal/agêntico; Plane = estado empresarial/compartilhado; MMS = memória e decisões;
  Git = verdade do código; Orca = espaço operacional; OpenCode/LIA/DSH/Kiro = execução.
- **Sem duplicação de backlog**: item do Plane só entra no Orc quando assumido e for
  decomposto em execução; vínculo por `sistema_origem` + `external_id`.
- **Roteamento de modelos**: persona em DeepSeek; análise profunda delegada a
  `salesforce/gpt-5.6-sol` (LIA); execução em massa em modelos LIA; Kiro até o fim do contrato.
- **Regra permanente**: projeto local sem índice no codebase-memory é indexado
  imediatamente, antes de exploração estrutural.
- **Contexto**: limiares desta política; checkpoint em `docs/_fork/` + MMS.

## Estado verificado

- Orc VPS: `2.2.1`, health 200, UI 200, API sem auth 401 (esperado).
- Orc board: 313 itens no período, 17 em WIP, stale ratio 92,3% — higiene pendente.
- `plane.cfnarede.dev`: responde 200 com TLS válido, mas serve **Docmost**, não Plane;
  não há containers Plane em execução no Podman do usuário. A rota não é uma instância
  Plane funcional hoje.
- Índice codebase-memory do Orc: solicitado em modo `full` (assíncrono).

## Criado

- Skill `gestao-portfolio-pessoal` (Hermes): fluxo de intake, classificação, contrato de
  delegação, verificação, painel e anti-padrões.

## Pendências

1. Confirmar por teste que a delegação para `gpt-5.6-sol` usa ferramentas (em execução).
2. Definir piloto de três frentes (DAIA, Orc, MMS/estudo) com métrica de trocas de contexto.
3. Higiene do board do Orc antes de torná-lo centro do portfólio.
4. Decidir destino do domínio `plane.cfnarede.dev` (restaurar Plane ou reapontar).

## Atualização — verificação do Orca e revisão

- `orca-linux` = CLI 1.4.258 (ELF static-pie): `open`, `serve`, `status`, `diagnostics`,
  `agent-context`, `reference`, `search`, `account`.
- `orca-ide` = symlink para launcher bash em `~/.cache/orca/appimage/launcher/`, que
  executa o binário Electron dentro do AppImage extraído (`resources/bin/orca-ide`).
- `/usr/bin/orca` = leitor de tela GNOME (pacote Debian, AT-SPI2). Homônimo, não é o Orca
  agente. Reinstalação desnecessária; app íntegro e apenas fechado.
- Revisão independente passa a usar Hermes/gpt-5.6-sol ou DSH com modelo LIA. Claude Code
  e Codex removidos do desenho: proprietários, não instalados, fora do foco OSS.
- Delegação validada: gpt-5.6-sol executou terminal e devolveu `DELEGACAO_OK` em 5,4 s.

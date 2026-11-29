# ADR-008 — Language and canonicality of project documents

**Status:** accepted (2026-11-29, Claudio; implementation of the P0 governance contract)
**Deciders:** Claudio
**Related:** docs/PRD.md, docs/CONVENTIONS.md, docs/_fork/analise-padrao-dev-agentico-2026-11-29.md

## Context

Orc is an international open-source project, but its documentation has no explicit rule for
canonical language or conflicting sources. The product PRD is in English, while an earlier
convention requires new specs in Portuguese. Accepted ADR-001–005 are in Portuguese; proposed
Orc-001 evolution documents under `.specs/` are also in Portuguese. Silently translating an
accepted decision would make it unclear which text was actually approved.

## Decision

- `docs/PRD.md` is the canonical product PRD. `AGENTS.md`, `README.md`, all new ADRs and all new
  specs are canonical in English. Existing documents retain their historical status; this rule
  does not retroactively approve or translate them.
- Portuguese is permitted in `docs/_fork/**` and working notes as non-normative working history.
  These records cannot override a canonical requirement or an accepted decision.
- Accepted ADR-001–005 remain unchanged in this round. Their Portuguese accepted text is the
  authoritative decision. A future change may add a one-line English summary at the top of each
  with a pointer to the original text; any full English translation must link to the source ADR
  and identify itself as traceable, not a replacement. A substantive change requires a new ADR,
  not a rewrite of an accepted one.
- `.specs/STATE.md` and `.specs/PRD.md` remain Portuguese working records for the proposed
  Orc-001 evolution until approval. They are not the canonical product PRD or approved product
  requirements. Promotion to a canonical artifact requires review, approval, and an English
  translation that preserves the source and provenance; neither file is deleted or translated
  in this round.
- **Precedence on disagreement:** an accepted ADR governs its own decision, including the
  original Portuguese text of ADR-001–005; the canonical `docs/PRD.md` governs product
  requirements unless an accepted ADR explicitly changes a decision; an approved English spec
  governs its own feature within those constraints. `AGENTS.md` provides operational guidance,
  not replacement requirements. Proposed specs, `.specs/` working records, `docs/_fork/**`,
  translations and working notes cannot overrule those sources. If two authoritative artifacts
  still conflict, stop and resolve the conflict by review/new ADR before implementation.

## Alternatives considered

- Keep specs in Portuguese and rely on readers to reconcile documents: no migration effort, but
  a continuing contradiction and a language barrier for contributors.
- Translate all accepted ADRs and proposed evolution records immediately: a uniform reading
  language, but high review cost and a risk of changing accepted meaning by translation.

## Consequences

- New normative work is accessible to international contributors, and the rule has one home.
- Historical decisions remain auditable; future translations carry explicit provenance rather
  than silently replacing approved text.
- Older specs and the proposed evolution still need reviewed, traceable translation before
  promotion. English summaries of ADR-001–005 are deferred because those files are outside the
  scope of this governance change.
- CI coverage was 50% before this decision. The Python 3.11 local measurement on 2026-11-29 is
  77% (383 tests), so the CI minimum is raised to the 70% target without excluding code. Claudio
  owns the target, due 2026-12-15; the Python 3.11/3.12/3.13 CI matrix must confirm it.

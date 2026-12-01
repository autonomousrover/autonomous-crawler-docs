# Additional context-preservation guidance

Source: text supplied by the user in the current conversation on 2026-11-30. The following preserves its substance in structured form. Product-history behavior and CLI commands are quoted research guidance, not independently verified instructions for the current environment.

## Distinguish source identities

The supplied guidance distinguishes ChatGPT conversation IDs from local Codex session IDs and warns against assuming that the same account makes all conversation histories interchangeable. For this project, the imported engineering discussion is specifically Codex thread `6b0cdc6f-0960-83e8-b6eb-9199c90c30ee`.

The source text contains attribution fragments “OpenAI Help Center +1” and “ChatGPT Learn +1” without source URLs. Those fragments are not usable citations. Verify any product-specific claims against current official documentation before relying on them.

## Option 1: use a conversation URL

The guidance proposes creating a ChatGPT shared link and asking Codex to extract technical requirements, architectural decisions, assumptions, and unresolved questions from that conversation. A shared link still requires a tool capable of retrieving its contents. Consider who can access the link before sharing source material.

Suggested prompt supplied by the user:

> Read the following ChatGPT conversation as background research for this project. Extract the technical requirements, architectural decisions, assumptions, and outstanding engineering questions.

No original ChatGPT conversation URL was supplied here.

## Option 2: preserve research in the repository

The recommended structure includes `AGENTS.md`, `README.md`, `docs/research/`, architecture, hardware, and requirements documents, plus eventual source code and experiments.

The supplied example names `docs/research/001-initial-chatgpt-research.md`. The available source is a Codex discussion, so this project uses `docs/research/001-initial-codex-research.md` and records its UUID. Add an independently supplied ChatGPT transcript as a separate source rather than renaming the Codex export.

The proposed agent instruction is to consult the research before architectural, hardware, navigation, perception, or energy-management decisions, treat recommendations as research hypotheses, and independently verify assumptions. The project's `AGENTS.md` carries that instruction with pointers to the actual files.

## Option 3: resume or branch a Codex session

The supplied guidance lists these CLI examples:

```sh
codex resume --all
codex resume <SESSION_ID>
codex fork <SESSION_ID>
```

They were not executed or checked against an installed CLI during this documentation update. The note says they apply to Codex sessions rather than converting a regular ChatGPT conversation into a resumable Codex session. This project imported messages through the available Codex thread reader instead.

## Engineering handoff contents

Preserve the original discussion alongside a structured handoff containing:

- Hardware architecture and a bill of materials, with unselected parts identified.
- Mechanical and electrical calculations with explicit assumptions.
- Monocular perception algorithms and evaluation needs.
- Autonomous navigation alternatives.
- Solar energy management.
- Relevant open source repositories and research papers, with verification status.
- Experimental hypotheses and unresolved engineering questions.
- Original conversation URL or another accurate provenance record.

The current handoff includes the available substance and marks missing source material. The earlier vehicle plan, original ChatGPT transcript, podcast transcript mentioned in the guidance, public provenance URL, and verified research-paper bibliography have not been supplied.

## Preservation record

- `001-initial-codex-research.md`: user and assistant message export from all six turns of the referenced Codex thread; excludes tools and reasoning.
- This file: structured preservation of the additional user-supplied guidance, with missing citations and unverified commands identified.
- `../engineering-handoff.md`: working synthesis, linked to topic documents and source records.

When original material arrives, add it with its source identity and update the synthesis. Keep hypotheses distinct from measured findings and user-approved decisions.

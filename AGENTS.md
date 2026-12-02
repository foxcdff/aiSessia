# Agent instructions

Read `docs/SPEC.md`, `docs/PLAN.md` and `CONVENTIONS.md` before changing code.

- Keep React, Django REST Framework and MySQL as the required stack.
- Use small, reviewable implementation steps.
- All schema changes must be Django migrations.
- Never commit `.env`, passwords, access tokens, refresh tokens or API keys.
- Never claim a test passed unless its command was actually run and its exit code was zero.
- Preserve actual Aider/OpenCode session exports in `docs/prompts/`; do not fabricate native transcripts.

# Agent instructions

Read `docs/SPEC.md`, `docs/PLAN.md` and `CONVENTIONS.md` before changing code.

- Keep React, Django REST Framework and MySQL as the required stack.
- Use small, reviewable implementation steps.
- All schema changes must be Django migrations.
- Never commit `.env`, passwords, access tokens, refresh tokens or API keys.
- Never claim a test passed unless its command was actually run and its exit code was zero.
- Preserve actual Aider/OpenCode session exports in `docs/prompts/`; do not fabricate native transcripts.
- For booking creation, lock the mechanic row with `select_for_update()` as the first query inside `transaction.atomic()`; only then check interval overlap and insert.
- Treat intervals as half-open: `existing.start_at < new_end AND existing.end_at > new_start`.
- Ignore cancelled and completed bookings when checking active conflicts.
- Never trust a client-supplied user id. Derive ownership from `request.user`.
- Keep client querysets ownership-scoped and add regression tests for direct access to another user's booking.
- Save booking status and its audit event in one transaction.
- Keep report aggregation in parameterized SQL; date constraints for bookings belong in the LEFT JOIN condition.
- Run concurrency tests against MySQL 8/InnoDB, not SQLite. Record actual commands and outcomes; never claim unexecuted checks passed.

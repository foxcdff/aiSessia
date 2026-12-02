# Project conventions

- Python: PEP 8, descriptive names, small service functions.
- API responses and user-facing errors are in Russian.
- Use Django ORM except the report endpoint, which intentionally uses parameterized SQL aggregation.
- All schema changes must be Django migrations.
- Booking intervals are timezone-aware and half-open.
- Keep permissions explicit; client querysets must be ownership-scoped.
- React components stay in `frontend/src/App.jsx` while the project is small; move components only when there is a clear benefit.
- Never claim a test passed unless its command was actually run and its exit code was zero.

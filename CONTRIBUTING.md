# Contributing

Thanks for taking a look! Aurora is a personal project, but issues and pull
requests are welcome.

## Workflow

1. Open an issue first for anything bigger than a small fix.
2. Branch from `main` (`feat/…`, `fix/…`, `chore/…`).
3. Keep PRs focused; fill in the PR template.
4. CI must pass (backend lint + tests, frontend build, Docker smoke test).
5. PRs are squash-merged; the PR title becomes the commit message.

## Commit messages

[Conventional Commits](https://www.conventionalcommits.org/):
`feat: …`, `fix: …`, `docs: …`, `refactor: …`, `test: …`, `chore: …`, `ci: …`.

## Local setup

See [Running locally](README.md#running-locally) in the README. Before pushing:

```bash
cd backend && ruff check . && ruff format --check . && python manage.py test chat
cd frontend && npm run build
```

## Secrets

Never commit `.env` files or API keys. Configuration comes from environment
variables; see `backend/.env.example`.

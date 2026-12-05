# CMS Content Pipeline

Python CLI that checks Markdown articles, blocks bad ones, creates WordPress drafts, and verifies them.

## Commands
- Tests: `pytest -v`
- Check: `python -m cms_pipeline check content/good-post.md`
- Publish (dry run by default): `python -m cms_pipeline publish <file> --cms wordpress [--publish]`
- Verify live page: `python -m cms_pipeline verify --url <url> --title "<title>"`

## Rules
- QA runs before any network call. Failed QA must never reach a CMS.
- Dry run is the default. Always create drafts, never publish live.
- Never print or log credentials. Secrets come from `.env`.
- New CMS = new class implementing `Publisher` in `publishers/`. Do not touch QA or CLI for it.
- Add a pytest test for every new rule. Use fake publishers in tests, never a real CMS.
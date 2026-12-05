# CMS Content Publishing Pipeline

A small command-line pipeline that checks a Markdown article **before** it reaches a CMS, blocks it if it fails QA, and otherwise creates a **draft** in WordPress and verifies that the draft arrived intact.

It is an MVP built to show the architecture of an SEO automation workflow: validation, safe defaults, an adapter interface for different CMSs, an audit log, and tests for the safety rules.

> Test environment only. It runs against a local WordPress site in Docker. No real client content or credentials are used.

## What it does

1. Loads a Markdown file with frontmatter.
2. Runs SEO and editorial QA (critical issues block, warnings do not).
3. Shows the planned CMS changes (dry run is the default).
4. With `--publish`, creates a **draft** in WordPress through the REST API.
5. Reads the draft back from the API and compares title, slug, content and status.
6. After the draft is published by a person, the pipeline opens the live page in Chromium with Playwright and checks it.
7. Writes every action to an audit log (never credentials).

## Architecture

```
Markdown file
   ↓
Content loader  → Content (CMS-independent model)
   ↓
SEO and editorial QA  → blocked? stop here, nothing is sent
   ↓
Publisher interface
   └── WordPress adapter   (Webflow, Shopify: roadmap)
   ↓
API response + audit log
   ↓
API verification (read the draft back)
   ↓
Human publishes the draft in the CMS
   ↓
Browser verification with Playwright (verify command)

```

| File | Job |
|---|---|
| `models.py` | `Content`: one article shape, independent of any CMS |
| `content_loader.py` | Parses a `.md` file into `Content`. Parses only, never validates |
| `seo_qa.py` | The rules. Returns a list of issues instead of raising errors |
| `publishers/base.py` | The `Publisher` interface every CMS adapter implements |
| `publishers/wordpress.py` | Translates `Content` into WordPress REST API calls |
| `audit_log.py` | Appends one JSON line per action to `audit_log.jsonl` |
| `cli.py` | Coordinates: load, QA, plan, publish, verify |
| `verify.py` | Opens a live page in Chromium and checks status, title, H1, canonical link, content and placeholders |

The core never knows which CMS it is talking to. Adding another CMS means writing a new class that implements `Publisher`, without touching the QA or the CLI.

## Content format

```markdown
---
title: "The Cost of Waiting to Use AI for Your Contract Management"
slug: "cost-of-waiting"
description: "A meta description between 140 and 160 characters."
status: "draft"
category: "Contract Management"
canonical_url: ""
---

# The Cost of Waiting to Use AI for Your Contract Management

Article body in Markdown.
```

## QA rules

| Rule | Severity |
|---|---|
| Title is required | critical |
| Slug is required | critical |
| Meta description is 140 to 160 characters | critical |
| Exactly one H1 | critical |
| No empty headings | critical |
| No placeholder text (`[INSERT...]`, `TBD`, `TODO`) | critical |
| Body has at least 300 words | critical |
| Links use valid URLs | critical |
| Forbidden phrases (for example "game-changing", "in today's world") | warning |
| Three or more sentences starting with the same words | warning |
| Repeated transition words ("moreover", "furthermore") | warning |

Critical issues block publishing. Warnings appear in the report but do not block.

## Setup

Requirements: Python 3.11+, Docker Desktop.

```powershell
# 1. Start the test WordPress site
cd wordpress-test
docker compose up -d
cd ..

# 2. Create the Python environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
playwright install chromium
```

Then in WordPress (http://localhost:8080/wp-admin):

1. Settings → Permalinks → **Post name**.
2. Create a category named **Contract Management**.
3. Create a user `pipeline_bot` with the **Author** role (least privilege, not an admin).
4. On that user's profile, create an **Application Password**.

The site needs `WP_ENVIRONMENT_TYPE` set to `local` in `wp-config.php`, otherwise WordPress hides Application Passwords on plain HTTP.

Copy `.env.example` to `.env` and fill it in. `.env` is ignored by Git.

```
WORDPRESS_BASE_URL=http://localhost:8080
WORDPRESS_USERNAME=pipeline_bot
WORDPRESS_APP_PASSWORD=<application password>
```

## Usage

```powershell
# Validate only
python -m cms_pipeline check content/good-post.md

# Show the plan, send nothing (default)
python -m cms_pipeline publish content/good-post.md --cms wordpress --dry-run

# Create the draft and verify it
python -m cms_pipeline publish content/good-post.md --cms wordpress --publish

# After a human publishes the draft in WordPress, verify the live page in a real browser
python -m cms_pipeline verify --url http://localhost:8080/cost-of-waiting/ --title "The Cost of Waiting to Use AI for Your Contract Management"
```

Exit codes: `0` success, `1` blocked by QA, `2` error (missing file, connection or HTTP error), `3` draft created but verification failed.

## Demo

**1. A deliberately bad article is blocked and nothing is sent**

![Blocked article](docs/images/01-blocked.png)

**2. A good article, dry run**

![Dry run](docs/images/02-dry-run.png)

**3. A good article published as a draft and verified through the API**

![Publish](docs/images/03-publish.png)

**4. The draft in the WordPress editor**

![WordPress draft](docs/images/04-wordpress-draft.png)

**5. Test results**

![pytest](docs/images/05-pytest.png)

**Live page verified in a real browser**

![Verify](docs/images/06-verify.png)

## Safety design

- **Dry run is the default.** Nothing is sent unless `--publish` is passed.
- **QA runs before any network call.** A failed article never reaches the CMS.
- **Always a draft.** The adapter ignores `status` in the frontmatter, so a human publishes from the CMS.
- **Least privilege.** The pipeline uses an Author-role user, not an admin.
- **Secrets stay out of the repo.** Credentials come from environment variables and are never printed or logged.
- **Clear HTTP errors.** 401, 403, 404 and 429 produce specific messages; 429 is marked retryable.
- **Read-back verification.** After creating the draft, the pipeline fetches it and checks title, slug, content and status.

## Tests

```powershell
pytest -v
```

26 tests, plus one optional browser test, cover the loader (including a regression test for files saved with a BOM), each QA rule, the publish command, and the page verification logic. The publish tests use a fake publisher, so they need no WordPress, no network and no credentials. They prove that dry run never sends a request and that failed QA never sends a request.

## Limitations

- Only the WordPress adapter exists.
- QA is rule-based. It catches mechanical problems, not accuracy or writing quality.
- Duplicate slug detection is not implemented yet.
- The meta description is checked as a warning, because plain WordPress does not output the excerpt as a meta description without an SEO plugin.
- The audit log is a local JSON Lines file.
- There are no live integration tests against the WordPress site; unit tests use a fake publisher.

## Roadmap

- Duplicate slug check against the CMS.
- An optional LLM reviewer behind a small interface (`qa/deterministic.py`, `qa/llm_reviewer.py`).
- Update and rollback commands.
- Webflow adapter, then Shopify, both implementing `Publisher`.

import argparse
import sys
from pathlib import Path

from .audit_log import log_event
from .content_loader import load_content
from .publishers.base import Publisher, PublisherError
from .publishers.wordpress import WordPressPublisher
from .seo_qa import has_blocking_issues, run_seo_qa
from .verify import VerifyError, evaluate_page, fetch_page


def get_publisher(cms: str) -> Publisher:
    if cms == "wordpress":
        return WordPressPublisher.from_env()
    raise PublisherError(f"Unsupported CMS: {cms}")


def run_qa(path: Path):
    content = load_content(path)
    issues = run_seo_qa(content)
    for issue in issues:
        print(f"[{issue.severity.upper()}] {issue.code}: {issue.message}")
    return content, has_blocking_issues(issues)


def cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2
    _, blocked = run_qa(path)
    if blocked:
        print(f"BLOCKED: {path} cannot be published.")
        return 1
    print(f"PASS: {path} is ready for the next step.")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    path = Path(args.file)
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        return 2

    content, blocked = run_qa(path)
    if blocked:
        print(f"BLOCKED: {path} failed QA. Nothing was sent to {args.cms}.")
        log_event({"action": "blocked", "cms": args.cms, "slug": content.slug})
        return 1

    print("\nPlanned changes:")
    print(f"  CMS:      {args.cms}")
    print(f"  Action:   create draft post")
    print(f"  Title:    {content.title}")
    print(f"  Slug:     {content.slug}")
    print(f"  Category: {content.category or '(none)'}")
    print(f"  Excerpt:  {len(content.description)} characters")

    if not args.publish:
        print("\nDRY RUN: nothing was sent. Add --publish to create the draft.")
        return 0

    try:
        publisher = get_publisher(args.cms)
        publisher.validate_connection()
        result = publisher.create_draft(content)
        problems = publisher.verify_content(result.id, content)
    except PublisherError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        log_event({"action": "error", "cms": args.cms, "slug": content.slug,
                   "error": str(exc), "retryable": exc.retryable})
        return 2

    log_event({"action": "create_draft", "cms": args.cms, "slug": content.slug,
               "post_id": result.id, "edit_url": result.edit_url,
               "response": result.raw, "verification_problems": problems})
    print(f"\nDraft created. ID: {result.id}")
    print(f"Edit URL: {result.edit_url}")
    if problems:
        print("VERIFICATION FAILED: " + "; ".join(problems), file=sys.stderr)
        return 3
    print("Verified through the API: title, slug, content, and status match.")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    try:
        data = fetch_page(args.url)
    except VerifyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    issues = evaluate_page(data, args.title or "")
    for issue in issues:
        print(f"[{issue.severity.upper()}] {issue.code}: {issue.message}")
    log_event({"action": "verify", "url": args.url, "issues": [i.code for i in issues]})
    if has_blocking_issues(issues):
        print(f"VERIFY FAILED: {args.url}")
        return 1
    print(f"VERIFIED in a real browser: {args.url}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cms_pipeline")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("check", help="Validate a Markdown file without publishing")
    check.add_argument("file")
    check.set_defaults(func=cmd_check)

    pub = sub.add_parser("publish", help="Run QA, then create a CMS draft")
    pub.add_argument("file")
    pub.add_argument("--cms", default="wordpress", choices=["wordpress"])
    mode = pub.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Show planned changes only (default)")
    mode.add_argument("--publish", action="store_true", help="Actually send the request")
    pub.set_defaults(func=cmd_publish)

    ver = sub.add_parser("verify", help="Open a live page in a browser and check it")
    ver.add_argument("--url", required=True)
    ver.add_argument("--title", help="Expected title and H1")
    ver.set_defaults(func=cmd_verify)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
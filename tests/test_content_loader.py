from cms_pipeline.content_loader import load_content


def test_loads_frontmatter_and_body(tmp_path):
    f = tmp_path / "post.md"
    f.write_text('---\ntitle: "Hello"\nslug: "hello"\n---\n\n# Hello\n\nBody text.\n', encoding="utf-8")

    content = load_content(f)

    assert content.title == "Hello"
    assert content.slug == "hello"
    assert "Body text." in content.body
    assert content.status == "draft"  # default

def test_loads_file_with_bom(tmp_path):
    f = tmp_path / "bom.md"
    # "\ufeff" is the BOM that some Windows editors put at the start of a file.
    f.write_text('\ufeff---\ntitle: "Hello"\nslug: "hello"\n---\n\n# Hello\n', encoding="utf-8")

    content = load_content(f)

    assert content.title == "Hello"
    assert content.slug == "hello"
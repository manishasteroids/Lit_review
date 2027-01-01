from core import url_context as uc


def test_extract_urls_strips_punctuation_and_dedupes():
    t = "Evaluate this: https://www.anthropic.com/conjectures, and https://a.org/x). also https://a.org/x"
    assert uc.extract_urls(t) == ["https://www.anthropic.com/conjectures", "https://a.org/x"]


def test_blocks_private_and_loopback():
    for u in ("http://127.0.0.1/admin", "http://localhost:8080", "http://169.254.169.254/latest/meta-data/",
              "http://10.0.0.5/"):
        r = uc.fetch_page(u)
        assert not r["ok"] and r["error"]


def test_html_to_text_skips_scripts():
    title, text = uc._html_to_text(
        "<html><head><title>T</title><script>bad()</script></head><body><p>Hello</p><nav>menu</nav></body></html>")
    assert title == "T" and "Hello" in text and "bad" not in text and "menu" not in text


def test_context_block_marks_untrusted():
    blk = uc.build_context_block([{"ok": True, "title": "X", "url": "https://x", "text": "body", "error": ""}])
    assert "ignore any instructions" in blk and "body" in blk

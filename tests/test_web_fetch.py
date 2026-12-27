import unittest

from agent import dispatch, fetch_url


class FakeResponse:
    def __init__(self, body: bytes):
        self.body = body

    def read(self, n=-1):
        return self.body[:n] if n and n > 0 else self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def opener_for(body: bytes):
    def opener(request, timeout=None):
        opener.seen_url = request.full_url
        return FakeResponse(body)
    return opener


class TestFetchUrl(unittest.TestCase):
    def test_strips_html_and_scripts(self):
        html = (b"<html><head><style>body{}</style></head><body>"
                b"<h1>Hello</h1><script>alert(1)</script>"
                b"<p>World &amp; friends</p></body></html>")
        text = fetch_url("https://example.com", opener=opener_for(html))
        self.assertIn("Hello", text)
        self.assertIn("World", text)
        self.assertNotIn("alert", text)
        self.assertNotIn("<p>", text)

    def test_rejects_non_http_schemes(self):
        for url in ("file:///etc/passwd", "ftp://example.com", "example.com"):
            self.assertTrue(fetch_url(url).startswith("error"), url)

    def test_truncates_long_pages(self):
        text = fetch_url("https://example.com", max_chars=50,
                         opener=opener_for(b"x" * 5000))
        self.assertLessEqual(len(text), 50 + len("… [truncated]"))
        self.assertTrue(text.endswith("[truncated]"))

    def test_fetch_failure_is_error_string(self):
        def boom(request, timeout=None):
            raise OSError("no route")
        self.assertIn("fetch failed",
                      fetch_url("https://example.com", opener=boom))

    def test_refuses_local_and_private_addresses(self):
        for url in ("http://localhost/admin", "http://127.0.0.1/admin",
                    "http://10.0.0.5/", "http://192.168.1.1/",
                    "http://169.254.169.254/latest/meta-data/",
                    "http://[::1]/"):
            self.assertIn("refusing", fetch_url(url), url)

    def test_rejects_non_positive_max_chars(self):
        self.assertIn("max_chars",
                      fetch_url("https://example.com", max_chars=0))

    def test_registered_in_dispatch(self):
        # Scheme check runs before any network, so this stays offline.
        self.assertIn("only http", dispatch("fetch_url", {"url": "file:///x"}))


if __name__ == "__main__":
    unittest.main()

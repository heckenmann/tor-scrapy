"""Check the legacy page parser and index contract without performing any network I/O."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from scrapy.http import HtmlResponse


class PageIndexTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1] / "scrapy" / "TorCrawler.py"
        spec = importlib.util.spec_from_file_location("demo_crawler", source)
        cls.module = importlib.util.module_from_spec(spec)
        with patch.dict(os.environ, {
            "urls": "https://fixture.test/",
            "opensearch": "http://index.test:9200",
        }):
            spec.loader.exec_module(cls.module)

    def parse(self, path, html, status=200):
        response = HtmlResponse(
            "https://fixture.test" + path, body=html.encode("utf-8"),
            status=status, encoding="utf-8",
        )
        with patch.object(self.module.requests, "get"), patch.object(
            self.module.requests, "post"
        ) as post:
            item = self.module.TorCrawler().parse_and_index_item(response)
            post.assert_called_once()
            args, kwargs = post.call_args
            return item, args[0], json.loads(kwargs["data"])

    def test_extracts_unicode_and_page_fields(self):
        html = '<html><head><title>Café</title></head><body><a href="/about">About</a></body></html>'
        item, _, _ = self.parse("/start", html)
        self.assertEqual(item["title"], "Café")
        self.assertEqual(item["body"], html)
        self.assertEqual(item["links"], ["/about"])
        self.assertEqual(item["domain"], "fixture.test")
        self.assertEqual(item["path"], "/start")
        self.assertEqual(item["http_status"], 200)

    def test_posts_exact_document_to_crawler_index_with_url_id(self):
        item, target, payload = self.parse("/record", "<title>Record</title>")
        expected_id = hashlib.sha256(b"https://fixture.test/record").hexdigest()
        self.assertEqual(item["url_hash"], expected_id)
        self.assertEqual(target, "http://index.test:9200/crawler/_doc/" + expected_id)
        self.assertEqual(payload, item)

    def test_missing_title_and_original_status_are_preserved(self):
        item, _, payload = self.parse("/not-found", "<p>Not found</p>", status=404)
        self.assertIsNone(item["title"])
        self.assertEqual(payload["http_status"], 404)

    def fixture_response(self):
        return HtmlResponse(
            "https://fixture.test/page", body=b"<title>Fixture</title>", encoding="utf-8"
        )

    def test_write_sets_timeout_and_avoids_unused_read(self):
        with patch.object(self.module.requests, "get") as get, patch.object(
            self.module.requests, "post"
        ) as post:
            crawler = self.module.TorCrawler()
            self.assertIsNotNone(crawler.parse_and_index_item(self.fixture_response()))
            self.assertEqual(post.call_args.kwargs.get("timeout"), 5)
            post.return_value.raise_for_status.assert_called_once_with()
            get.assert_not_called()

    def test_timeout_and_connection_failure_are_logged_without_emitting_item(self):
        for exception, message in (
            (self.module.requests.exceptions.Timeout, "timed out"),
            (self.module.requests.exceptions.ConnectionError, "ConnectionError"),
        ):
            with self.subTest(exception=exception.__name__):
                crawler = self.module.TorCrawler()
                with patch.object(self.module.requests, "get"), patch.object(
                    self.module.requests, "post", side_effect=exception("private details")
                ), self.assertLogs(crawler.name, level="ERROR") as logged:
                    self.assertIsNone(crawler.parse_and_index_item(self.fixture_response()))
                self.assertIn(message, logged.output[0])
                self.assertNotIn("private details", logged.output[0])

    def test_rejected_write_logs_status_without_emitting_item(self):
        response = self.module.requests.Response()
        response.status_code = 503
        response.url = "http://index.test:9200/crawler/_doc/fixture"
        crawler = self.module.TorCrawler()
        with patch.object(self.module.requests, "get"), patch.object(
            self.module.requests, "post", return_value=response
        ), self.assertLogs(crawler.name, level="ERROR") as logged:
            self.assertIsNone(crawler.parse_and_index_item(self.fixture_response()))
        self.assertIn("HTTP 503", logged.output[0])
        self.assertNotIn("index.test", logged.output[0])


if __name__ == "__main__":
    unittest.main()

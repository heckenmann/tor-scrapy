from scrapy.spiders import CrawlSpider, Rule
from scrapy.linkextractors.lxmlhtml import LxmlLinkExtractor
import os
import requests
import json
import hashlib
import datetime
from urllib.parse import urlparse

INDEX_TIMEOUT_SECONDS = 5


class TorCrawler(CrawlSpider):
    name = "torcrawler"
    depth_limit=0
    start_urls = os.environ["urls"].split(",")
    allowed_domains = ["onion"]
    elasticsearch = os.environ["opensearch"]
    postSite = elasticsearch + "/crawler/_doc/"

    rules = (
        Rule(
            LxmlLinkExtractor(
                allow=(),
            ),
            follow=True,
            callback="parse_and_index_item",
        ),
    )

    def parse_and_index_item(self, response):
        current_page = {}
        current_page["title"] = response.css("head title ::text").extract_first()
        current_page["url"] = response.url
        current_page["timestamp"] = datetime.datetime.now().isoformat()
        current_page["url_hash"] = hashlib.sha256(current_page["url"].encode('utf-8')).hexdigest()
        current_page["body"] = response.body.decode('utf-8')
        current_page["domain"] = urlparse(response.url).netloc
        current_page["path"] = urlparse(response.url).path
        current_page["links"] = response.xpath("//a/@href").extract()
        current_page["http_status"] = response.status
        document_id = current_page["url_hash"]
        try:
            result = requests.post(
                self.postSite + document_id,
                data=json.dumps(current_page),
                headers={"Content-Type": "application/json"},
                timeout=INDEX_TIMEOUT_SECONDS,
            )
            result.raise_for_status()
        except requests.exceptions.Timeout:
            self.logger.error("OpenSearch indexing timed out for document %s", document_id)
            return None
        except requests.exceptions.HTTPError as error:
            status = error.response.status_code if error.response is not None else "unknown"
            self.logger.error(
                "OpenSearch indexing failed for document %s (HTTP %s)", document_id, status
            )
            return None
        except requests.exceptions.RequestException as error:
            self.logger.error(
                "OpenSearch indexing failed for document %s (%s)",
                document_id, type(error).__name__,
            )
            return None

        return current_page

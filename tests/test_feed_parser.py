import unittest

from ainews.feed_parser import parse_feed_document, replace_article_url
from ainews.models import SourceDefinition

RSS_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Sample Feed</title>
    <item>
      <title>OpenAI launches a new reasoning model</title>
      <link>https://example.com/news/openai?utm_source=newsletter</link>
      <description><![CDATA[<p>Detailed summary.</p>]]></description>
      <pubDate>Tue, 07 Apr 2026 08:00:00 GMT</pubDate>
    </item>
  </channel>
</rss>
"""


ATOM_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Sample Atom</title>
  <entry>
    <title>Coding agents on SWE-bench</title>
    <link rel="alternate" type="text/html" href="https://example.com/papers/agents?utm_source=feed"/>
    <link rel="related" type="application/pdf" href="https://example.com/papers/agents.pdf"/>
    <summary>A coding-agent benchmark.</summary>
    <published>2026-12-07T00:00:00Z</published>
  </entry>
  <entry>
    <title>v1.2.3</title>
    <link rel="alternate" type="text/html" href="https://example.com/releases/v1.2.3"/>
    <content type="html">&lt;p&gt;Agent harness release.&lt;/p&gt;</content>
    <updated>2026-12-08T00:00:00Z</updated>
  </entry>
</feed>
"""


class FeedParserTestCase(unittest.TestCase):
    def test_parse_rss_document(self) -> None:
        source = SourceDefinition(
            id="sample",
            name="Sample",
            url="https://example.com/feed",
            region="international",
            language="en",
            country="US",
            topic="news",
        )

        articles = parse_feed_document(RSS_SAMPLE, source)

        self.assertEqual(len(articles), 1)
        article = articles[0]
        self.assertEqual(article.title, "OpenAI launches a new reasoning model")
        self.assertEqual(article.summary, "Detailed summary.")
        self.assertEqual(article.canonical_url, "https://example.com/news/openai")

    def test_parse_atom_paper_and_release_entries(self) -> None:
        source = SourceDefinition(
            id="sample-atom",
            name="Sample Atom",
            url="https://example.com/feed.atom",
            region="international",
            language="en",
            country="US",
            topic="paper",
            kind="atom",
        )

        articles = parse_feed_document(ATOM_SAMPLE, source)

        self.assertEqual(len(articles), 2)
        paper, release = articles
        self.assertEqual(paper.title, "Coding agents on SWE-bench")
        self.assertEqual(paper.url, "https://example.com/papers/agents?utm_source=feed")
        self.assertEqual(paper.canonical_url, "https://example.com/papers/agents")
        self.assertEqual(paper.summary, "A coding-agent benchmark.")
        self.assertEqual(release.title, "v1.2.3")
        self.assertEqual(release.url, "https://example.com/releases/v1.2.3")
        self.assertEqual(release.summary, "Agent harness release.")

    def test_replace_article_url_preserves_original_link_metadata(self) -> None:
        source = SourceDefinition(
            id="sample",
            name="Sample",
            url="https://example.com/feed",
            region="international",
            language="en",
            country="US",
            topic="news",
        )
        article = parse_feed_document(RSS_SAMPLE, source)[0]

        updated = replace_article_url(
            article,
            url="https://openai.com/index/new-model/",
            canonical_url="https://openai.com/index/new-model/",
            original_url=article.url,
            resolution="google_news",
        )

        self.assertEqual(updated.url, "https://openai.com/index/new-model/")
        self.assertEqual(updated.canonical_url, "https://openai.com/index/new-model")
        self.assertEqual(updated.raw_payload["original_link"], "https://example.com/news/openai?utm_source=newsletter")
        self.assertEqual(updated.raw_payload["resolved_link"], "https://openai.com/index/new-model/")
        self.assertEqual(updated.raw_payload["link"], "https://openai.com/index/new-model/")

    def test_rejects_html_payload(self) -> None:
        source = SourceDefinition(
            id="sample",
            name="Sample",
            url="https://example.com/feed",
            region="international",
            language="en",
            country="US",
            topic="news",
        )

        with self.assertRaises(ValueError):
            parse_feed_document("<html><body>not a feed</body></html>", source)


if __name__ == "__main__":
    unittest.main()

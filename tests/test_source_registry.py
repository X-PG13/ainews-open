import unittest
from pathlib import Path

from ainews.models import ArticleRecord
from ainews.service import NewsService
from ainews.source_registry import SourceRegistry
from ainews.utils import utc_now

AGENT_SOURCE_IDS = (
    "arxiv-llm-agents",
    "arxiv-coding-agents",
    "arxiv-agent-benchmarks",
    "google-news-agent-coding",
    "google-news-zh-agents",
    "anthropic-news",
    "mistral-news",
    "qwen-blog",
    "microsoft-research-blog",
    "google-research-blog",
    "allenai-blog",
    "bair-blog",
    "stanford-crfm",
    "cmu-ml-blog",
    "mit-ai-news",
    "github-claude-code",
    "github-openai-codex",
    "github-aider",
    "github-openhands",
    "github-gemini-cli",
    "github-qwen-code",
    "github-kimi-code",
    "github-deepseek-harness",
    "github-langgraph",
    "github-smolagents",
    "github-openai-agents",
    "github-google-adk",
    "github-ms-agent-framework",
    "github-swe-bench",
    "github-osworld",
    "github-harbor",
)


def _article(source, title: str, summary: str = "") -> ArticleRecord:
    slug = str(abs(hash(title)))
    return ArticleRecord(
        source_id=source.id,
        source_name=source.name,
        title=title,
        url=f"https://example.com/{slug}",
        canonical_url=f"https://example.com/{slug}",
        summary=summary,
        published_at=utc_now(),
        discovered_at=utc_now(),
        language=source.language,
        region=source.region,
        country=source.country,
        topic=source.topic,
        content_hash=slug,
        dedup_key=slug,
    )


class SourceRegistryContractTestCase(unittest.TestCase):
    def setUp(self) -> None:
        source_file = Path(__file__).resolve().parents[1] / "src" / "ainews" / "sources.default.json"
        self.sources = SourceRegistry(source_file).list_sources()
        self.by_id = {source.id: source for source in self.sources}

    def test_default_sources_file_loads_and_keeps_core_mix(self) -> None:
        sources = self.sources

        self.assertGreaterEqual(len(sources), 8)
        self.assertEqual(len({source.id for source in sources}), len(sources))
        self.assertEqual(len({source.url for source in sources}), len(sources))
        self.assertIn("domestic", {source.region for source in sources})
        self.assertIn("international", {source.region for source in sources})

        for source in sources:
            self.assertTrue(source.id)
            self.assertTrue(source.name)
            self.assertTrue(source.url.startswith("http"))
            self.assertIn(source.kind, {"rss", "atom"})
            self.assertGreater(source.max_items, 0)
            self.assertLessEqual(source.max_items, 100)

    def test_default_sources_cover_agents_coding_and_benchmarks(self) -> None:
        for source_id in AGENT_SOURCE_IDS:
            self.assertIn(source_id, self.by_id)
        for source_id in ("openai-news", "deepmind-blog", "google-ai-blog", "huggingface-blog", "36kr-ai"):
            self.assertIn(source_id, self.by_id)

        topics = {source.topic for source in self.sources}
        self.assertTrue({"news", "company", "paper", "research", "opensource"} <= topics)

        papers = [source for source in self.sources if source.topic == "paper"]
        self.assertGreaterEqual(len(papers), 3)
        self.assertTrue(all(source.kind == "atom" for source in papers))
        self.assertTrue(all("export.arxiv.org/api/query" in source.url for source in papers))
        self.assertTrue(all("ti:" in source.url for source in papers))

        github = [source for source in self.sources if source.id.startswith("github-")]
        self.assertGreaterEqual(len(github), 20)
        self.assertTrue(all(source.kind == "atom" for source in github))
        self.assertTrue(all(source.url.endswith("/releases.atom") for source in github))
        self.assertTrue(all(source.topic == "opensource" for source in github))

        anthropic = self.by_id["anthropic-news"]
        self.assertIn("news.google.com/rss/search", anthropic.url)
        self.assertIn("site:anthropic.com", anthropic.url)

        domestic = self.by_id["36kr-ai"].include_keywords
        for term in ("智能体", "编程助手", "代码助手", "工具调用", "SWE-bench", "agents", "agentic"):
            self.assertIn(term, domestic)
        global_news = self.by_id["google-news-global-ai"].include_keywords
        for term in ("agent", "agents", "agentic", "coding agent", "multi-agent", "tool use", "swe-bench"):
            self.assertIn(term, global_news)

        self.assertIn("nightly", self.by_id["github-gemini-cli"].exclude_keywords)
        self.assertIn("nightly", self.by_id["github-qwen-code"].exclude_keywords)
        self.assertIn("canary", self.by_id["github-kimi-code"].exclude_keywords)
        self.assertIn("bleeding", self.by_id["github-pydantic-ai"].exclude_keywords)
        self.assertGreaterEqual(self.by_id["github-gemini-cli"].max_items, 8)

    def test_broadened_keywords_keep_agent_items_and_drop_prerelease_noise(self) -> None:
        domestic = self.by_id["ithome-ai"]
        kept = NewsService._filter_articles(
            domestic.include_keywords,
            domestic.exclude_keywords,
            [
                _article(domestic, "开源编程助手刷新 SWE-bench 成绩"),
                _article(domestic, "多智能体框架支持工具调用"),
                _article(domestic, "手机评测：新款续航与拍照"),
            ],
        )
        self.assertEqual(
            [item.title for item in kept],
            ["开源编程助手刷新 SWE-bench 成绩", "多智能体框架支持工具调用"],
        )

        global_news = self.by_id["google-news-global-ai"]
        kept = NewsService._filter_articles(
            global_news.include_keywords,
            global_news.exclude_keywords,
            [
                _article(global_news, "Coding agents set a new multi-agent SWE-bench mark"),
                _article(global_news, "City council approves the annual budget"),
            ],
        )
        self.assertEqual(
            [item.title for item in kept],
            ["Coding agents set a new multi-agent SWE-bench mark"],
        )

        gemini = self.by_id["github-gemini-cli"]
        kept = NewsService._filter_articles(
            gemini.include_keywords,
            gemini.exclude_keywords,
            [
                _article(gemini, "Release v0.73.0-nightly.20261208"),
                _article(gemini, "Release v0.72.1"),
            ],
        )
        self.assertEqual([item.title for item in kept], ["Release v0.72.1"])


if __name__ == "__main__":
    unittest.main()


from ddgs import DDGS

from html.parser import HTMLParser
from urllib.request import Request, urlopen
from urllib.parse import urlparse
import re



class WebpageTextExtractor(HTMLParser):
    """Extract article text while ignoring page navigation."""

    def __init__(self):
        super().__init__()

        self.text_parts = []
        self.article_parts = []

        self.skip_depth = 0
        self.article_depth = 0

        self.skip_tags = {
            "script",
            "style",
            "noscript",
            "svg",
            "nav",
            "header",
            "footer",
            "aside",
            "form",
            "button"
        }

    def handle_starttag(self, tag, attrs):

        tag = tag.lower()

        if tag in self.skip_tags:
            self.skip_depth += 1

        if tag in {"main", "article"}:
            self.article_depth += 1

    def handle_endtag(self, tag):

        tag = tag.lower()

        if tag in self.skip_tags:
            self.skip_depth = max(
                0,
                self.skip_depth - 1
            )

        if tag in {"main", "article"}:
            self.article_depth = max(
                0,
                self.article_depth - 1
            )

    def handle_data(self, data):

        if self.skip_depth:
            return

        cleaned = data.strip()

        if not cleaned:
            return

        self.text_parts.append(cleaned)

        if self.article_depth > 0:
            self.article_parts.append(cleaned)

    def get_text(self):

        # Prefer actual article/main content.
        # Fall back to page text if no article container exists.
        parts = (
            self.article_parts
            if self.article_parts
            else self.text_parts
        )

        return " ".join(parts)




def fetch_page_content(
    url: str,
    max_chars: int = 8000
) -> dict[str, str]:
    """
    Retrieve and validate webpage content.

    Returns article content alongside its retrieval status.
    """

    import trafilatura
    from urllib.request import Request, urlopen
    from urllib.parse import urlparse
    from urllib.error import HTTPError, URLError

    result = {
        "content": "",
        "status": "unavailable",
        "final_url": url,
        "http_status": ""
    }

    try:
        parsed = urlparse(url)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
        ):
            result["status"] = "invalid_url"
            return result

        request = Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/120.0.0.0 "
                    "Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml"
            }
        )

        with urlopen(request, timeout=15) as response:

            result["http_status"] = str(response.status)
            result["final_url"] = response.geturl()

            content_type = response.headers.get(
                "Content-Type", ""
            )

            if "text/html" not in content_type.lower():
                result["status"] = "insufficient_content"
                return result

            html = response.read(
                1_000_000
            ).decode("utf-8", errors="replace")

        extracted = trafilatura.extract(
            html,
            include_comments=False,
            include_tables=True,
            favor_precision=True
        )

        if not extracted or len(extracted.strip()) < 500:
            result["status"] = "insufficient_content"
            print(f"Insufficient article content: {url}")
            return result

        result["content"] = extracted[:max_chars]
        result["status"] = "verified"

        print(
            f"Verified article: {result['final_url']} "
            f"({len(extracted)} characters)"
        )

        return result

    except HTTPError as error:

        result["http_status"] = str(error.code)

        print(
            f"HTTP error {error.code}: {url}"
        )

        return result

    except (URLError, TimeoutError, OSError) as error:

        print(
            f"Page unavailable: {url} — {error}"
        )

        return result

    except Exception as error:

        print(
            f"Article extraction failed: {url} — {error}"
        )

        return result



def is_usable_result(
    title: str,
    snippet: str
) -> bool:
    """
    Reject obviously contaminated or low-quality
    search-result snippets.
    """

    if not title or not snippet:
        return False

    # Reject suspiciously long titles that may contain
    # multiple merged search-result titles.
    if len(title) > 120:
        return False

    # Reject unusually long snippets that may contain
    # several merged articles or unrelated extracts.
    if len(snippet) > 450:
        return False

    snippet_lower = snippet.lower()

    contamination_markers = [
        "see full list on",
        "people also ask",
        "related searches",
        "search results for"
    ]

    if any(
        marker in snippet_lower
        for marker in contamination_markers
    ):
        return False

    return True



def is_relevant_result(
    query: str,
    title: str,
    snippet: str
) -> bool:
    """
    Check whether a search result is relevant
    to the requested research topic.
    """

    text = f"{title} {snippet}".lower()
    query_words = set(query.lower().split())

    relevant_terms = {
        "complaint",
        "complaints",
        "customer",
        "customers",
        "management",
        "service",
        "support",
        "satisfaction",
        "resolution",
        "feedback",
        "retention",
        "business",
        "strategy",
        "strategies"
    }

    matching_query_words = sum(
        1 for word in query_words
        if word in text
    )

    matching_relevant_terms = sum(
        1 for term in relevant_terms
        if term in text
    )

    return (
        matching_query_words >= 1
        and matching_relevant_terms >= 2
    )





def search_web(
    query: str,
    max_results: int = 5
) -> list[dict[str, str]]:
    """
    Search the web, retrieve candidate articles, and record
    whether each webpage contains verified article content.
    """

    from urllib.parse import urlparse

    if not query or not query.strip():
        return []

    search_queries = [
        query.strip(),
        f"{query.strip()} best practices",
        f"{query.strip()} research findings"
    ]

    backends = ["yahoo", "bing", "google", "yandex"]

    failed_backends = set()
    sources = []
    seen_urls = set()

    blocked_domains = (
        "bing.com",
        "doubleclick.net",
        "googleadservices.com",
        "googlesyndication.com"
    )

    for search_query in search_queries:

        for backend in backends:

            # Do not retry a provider that already failed.
            if backend in failed_backends:
                continue

            try:
                with DDGS() as ddgs:
                    results = ddgs.text(
                        search_query,
                        max_results=max_results,
                        backend=backend
                    )

                for result in results:

                    title = (
                        result.get("title") or ""
                    ).strip()

                    url = (
                        result.get("href")
                        or result.get("url")
                        or ""
                    ).strip()

                    snippet = (
                        result.get("body")
                        or result.get("snippet")
                        or ""
                    ).strip()

                    # Validate URL.
                    parsed = urlparse(url)

                    if parsed.scheme not in ("http", "https"):
                        continue

                    if not parsed.hostname:
                        continue

                    hostname = parsed.hostname.lower()

                    if any(
                        hostname == domain
                        or hostname.endswith("." + domain)
                        for domain in blocked_domains
                    ):
                        continue

                    if "/aclick" in parsed.path.lower():
                        continue

                    # Avoid duplicate URLs.
                    if url in seen_urls:
                        continue

                    # Filter low-quality search results.
                    if not is_usable_result(title, snippet):
                        continue

                    # Filter irrelevant results.
                    if not is_relevant_result(
                        query,
                        title,
                        snippet
                    ):
                        continue

                    seen_urls.add(url)

                    # Retrieve and validate the actual webpage.
                    article_result = fetch_page_content(url)

                    final_url = article_result["final_url"]
                    article_content = article_result["content"]
                    retrieval_status = article_result["status"]

                    # Store both the search result and retrieval evidence.
                    sources.append({
                        "title": title,
                        "url": final_url,
                        "original_url": url,
                        "snippet": snippet,
                        "content": article_content,
                        "retrieval_status": retrieval_status,
                        "http_status": article_result["http_status"]
                    })

                    print(
                        f"RESEARCH SOURCE ADDED: {title}"
                    )

                    print(
                        f"RETRIEVAL STATUS: {retrieval_status}"
                    )

                    if retrieval_status == "verified":
                        print(
                            f"ARTICLE CONTENT: "
                            f"{len(article_content)} characters verified"
                        )
                    else:
                        print(
                            "ARTICLE CONTENT: "
                            "Not verified; retained as candidate only"
                        )

                    if len(sources) >= max_results:
                        return sources

            except Exception as error:

                failed_backends.add(backend)

                print(
                    f"Search provider '{backend}' failed. "
                    f"Skipping it for this search operation: {error}"
                )

    return sources







from app.llm import generate_response


def extract_relevant_evidence(
    objective: str,
    content: str,
    max_sentences: int = 8
) -> list[str]:
    """
    Extract sentences most relevant to the research objective.
    Uses deterministic keyword matching, not an LLM.
    """

    import re

    if not objective or not content:
        return []

    stopwords = {
        "the", "and", "for", "are", "was", "were",
        "with", "that", "this", "from", "into", "about",
        "what", "how", "why", "when", "where", "which",
        "their", "they", "them", "these", "those",
        "can", "could", "should", "would", "will",
        "does", "have", "has", "had", "been", "being",
        "its", "our", "your", "business", "businesses"
    }

    def get_keywords(text: str) -> set[str]:
        words = re.findall(
            r"\b[a-zA-Z][a-zA-Z'-]{2,}\b",
            text.lower()
        )

        return {
            word for word in words
            if word not in stopwords
        }

    objective_keywords = get_keywords(objective)

    if not objective_keywords:
        return []

    sentences = re.split(
        r"(?<=[.!?])\s+",
        content
    )

    ranked_sentences = []
    seen_sentences = set()

    for position, sentence in enumerate(sentences):

        sentence = re.sub(
            r"\s+",
            " ",
            sentence
        ).strip()

        if len(sentence) < 40:
            continue

        if len(sentence) > 600:
            continue

        normalized = sentence.lower()

        if normalized in seen_sentences:
            continue

        seen_sentences.add(normalized)

        sentence_keywords = get_keywords(sentence)

        matching_keywords = (
            objective_keywords & sentence_keywords
        )

        score = len(matching_keywords)

        if score == 0:
            continue

        ranked_sentences.append({
            "sentence": sentence,
            "score": score,
            "position": position
        })

    ranked_sentences.sort(
        key=lambda item: (
            -item["score"],
            item["position"]
        )
    )

    selected = ranked_sentences[:max_sentences]

    # Restore the original article order.
    selected.sort(
        key=lambda item: item["position"]
    )

    return [
        item["sentence"]
        for item in selected
    ]





def synthesize_research(
    objective: str,
    sources: list[dict[str, str]]
) -> str:
    """
    Build an evidence-grounded research report.

    Only verified article content is used for findings.
    Search snippets and inaccessible pages are excluded
    from factual synthesis.
    """

    if not sources:
        return (
            "# Research Report\n\n"
            f"**Research Objective:** {objective}\n\n"
            "No research sources were retrieved."
        )

    verified_sources = [
        source for source in sources
        if source.get("retrieval_status") == "verified"
        and len(source.get("content", "").strip()) >= 500
    ]

    unverified_sources = [
        source for source in sources
        if source not in verified_sources
    ]

    report = [
        "# NEXUS AI — Research Evidence Report",
        "",
        f"**Research Objective:** {objective}",
        "",
        "## 1. Executive Summary",
        ""
    ]

    if not verified_sources:
        report.append(
            "No sources passed webpage and article-content "
            "verification. Therefore, no factual research "
            "findings have been generated."
        )
    else:
        report.append(
            f"{len(verified_sources)} source(s) passed retrieval "
            "verification and were considered for evidence extraction."
        )

    report.extend([
        "",
        "## 2. Source-by-Source Findings",
        ""
    ])

    total_findings = 0

    for index, source in enumerate(verified_sources, start=1):

        title = source.get("title", "Untitled source")
        url = source.get("url", "")
        content = source.get("content", "")

        findings = extract_relevant_evidence(
            objective,
            content,
            max_sentences=8
        )

        report.extend([
            f"### Source {index}: {title}",
            "",
            f"**URL:** {url}",
            "",
            "**Retrieval Status:** Verified",
            ""
        ])

        if findings:
            for finding in findings:
                report.append(f"- {finding}")

            total_findings += len(findings)

        else:
            report.append(
                "No sufficiently relevant evidence sentences "
                "were selected from this article."
            )

        report.append("")

    report.extend([
        "## 3. Evidence Overview",
        "",
        f"- Verified sources: {len(verified_sources)}",
        f"- Unverified or inaccessible sources: "
        f"{len(unverified_sources)}",
        f"- Selected evidence sentences: {total_findings}",
        ""
    ])

    report.extend([
        "## 4. Business Implications",
        "",
        "Business implications have not been generated "
        "automatically because the extracted evidence must "
        "be reviewed before drawing conclusions. "
        "The findings above provide the evidence base for "
        "the Strategy Agent.",
        "",
        "## 5. Evidence Limitations",
        ""
    ])

    if unverified_sources:
        for source in unverified_sources:
            title = source.get("title", "Untitled source")
            status = source.get(
                "retrieval_status",
                "unknown"
            )
            http_status = source.get("http_status", "")

            report.append(
                f"- **{title}** — Status: {status}"
                + (
                    f", HTTP status: {http_status}"
                    if http_status else ""
                )
            )
    else:
        report.append(
            "All retrieved sources passed webpage and "
            "article-content verification."
        )

    report.extend([
        "",
        "Search-result snippets and inaccessible webpages "
        "were not treated as verified article evidence.",
        "",
        "## 6. Research Gaps",
        "",
        "Further research may be needed where the available "
        "verified articles do not provide sufficient evidence "
        "to answer the research objective.",
        "",
        "---",
        "*Generated by NEXUS AI Research Agent.*"
    ])

    return "\n".join(report)

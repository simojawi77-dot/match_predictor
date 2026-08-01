"""Stage 2 — Analyse news articles and classify them.

Each article is classified into one of three categories:

* ``confirmed``  — أخبار مؤكدة (high confidence, credible source keywords)
* ``doubtful``   — أخبار مشكوك فيها (medium confidence)
* ``fake``       — أخبار زائفة (low confidence, sensational keywords)

Confidence is derived from a scoring model based on the source domain and
the presence of sensational/unverified language.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from app.models.schemas import NewsItem

# Sources that are generally considered reliable for football news.
TRUSTED_SOURCES = [
    "bbc.com",
    "sky sports",
    "espn",
    "goal.com",
    "the guardian",
    "theathletic",
    "reuters",
    "90min",
    "marca",
    "as.com",
    "lequipe",
    "kicker",
    "gazzetta",
    "bild",
    "record",
]

# Sensational / clickbait wording that lowers trust.
SENSATIONAL_KEYWORDS = [
    "shock",
    "breaking",
    "exclusive",
    "bombshell",
    "leaked",
    "sources claim",
    "reportedly",
    "rumors",
    "rumours",
    "gossip",
    "insider",
    "secret",
    "unbelievable",
    "you won't believe",
]

# Wording that signals a verified/confirmed story.
CONFIRMATION_KEYWORDS = [
    "confirmed",
    "official",
    "announced",
    "according to",
    "signed",
    "completed",
    "statement",
    "press conference",
    "live",
]


def _domain(url: str) -> str:
    """Extract a readable domain from a URL."""
    m = re.search(r"https?://(?:www\.)?([^/]+)", url or "")
    return m.group(1).lower() if m else ""


def _trust_score(source: str, url: str) -> float:
    """Return a base trust score in [0, 1] for a news source."""
    domain = _domain(url)
    text = f"{source} {domain}".lower()
    if any(t in text for t in TRUSTED_SOURCES):
        return 0.9
    if any(keyword in text for keyword in SENSATIONAL_KEYWORDS):
        return 0.2
    return 0.5


def classify_article(article: dict[str, Any]) -> NewsItem:
    """Classify a single raw article into a NewsItem with confidence."""
    title = article.get("title") or ""
    source = (article.get("source") or {}).get("name") or "unknown"
    url = article.get("url") or ""
    published = article.get("publishedAt")

    trust = _trust_score(source, url)
    title_lower = title.lower()

    # Punish sensational language.
    sensational_hits = sum(1 for kw in SENSATIONAL_KEYWORDS if kw in title_lower)
    trust -= sensational_hits * 0.15

    # Reward confirmation language.
    confirmation_hits = sum(1 for kw in CONFIRMATION_KEYWORDS if kw in title_lower)
    trust += confirmation_hits * 0.05

    trust = max(0.0, min(1.0, trust))

    if trust >= 0.7:
        category, label = "confirmed", "مؤكد"
    elif trust >= 0.4:
        category, label = "doubtful", "مشكوك فيه"
    else:
        category, label = "fake", "زائف"

    published_at = None
    if published:
        try:
            published_at = datetime.fromisoformat(published.replace("Z", "+00:00"))
        except ValueError:
            published_at = None

    reason_parts = [f"مصدر: {source}"]
    if sensational_hits:
        reason_parts.append(f"يحتوي على {sensational_hits} كلمة مثيرة للشك")
    if confirmation_hits:
        reason_parts.append(f"يحتوي على {confirmation_hits} عبارة تأكيد")

    return NewsItem(
        title=title,
        source=source,
        published_at=published_at,
        url=url,
        category=category,  # type: ignore[arg-type]
        category_label=label,
        confidence=round(trust, 2),
        reason=" — ".join(reason_parts),
    )


def analyze_news(articles: list[dict[str, Any]]) -> list[NewsItem]:
    """Classify a list of raw articles and sort by confidence (desc)."""
    classified = [classify_article(a) for a in articles if a.get("title")]
    classified.sort(key=lambda item: item.confidence, reverse=True)
    return classified


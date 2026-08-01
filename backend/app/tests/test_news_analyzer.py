"""Tests for the news classifier (Stage 2)."""
from app.services.news_analyzer import analyze_news, classify_article


def test_classify_confirmed_article():
    article = {
        "title": "Official: Club confirms new signing completed",
        "source": {"name": "BBC Sport"},
        "url": "https://www.bbc.com/sport/football",
        "publishedAt": "2025-01-01T10:00:00Z",
    }
    item = classify_article(article)
    assert item.category == "confirmed"
    assert item.confidence >= 0.7


def test_classify_fake_article():
    article = {
        "title": "Shock bombshell leaked secret transfer you won't believe",
        "source": {"name": "Random Gossip Blog"},
        "url": "https://randomblog.example.com",
        "publishedAt": "2025-01-01T10:00:00Z",
    }
    item = classify_article(article)
    assert item.category == "fake"
    assert item.confidence < 0.4


def test_classify_doubtful_article():
    article = {
        "title": "Team might change formation next week",
        "source": {"name": "Unknown Source"},
        "url": "https://unknown.example.com",
        "publishedAt": "2025-01-01T10:00:00Z",
    }
    item = classify_article(article)
    assert item.category == "doubtful"


def test_analyze_news_skips_empty_titles():
    articles = [
        {"title": "Real news about the match", "source": {"name": "ESPN"}, "url": "https://espn.com"},
        {"title": "", "source": {"name": "Empty"}, "url": ""},
    ]
    result = analyze_news(articles)
    assert len(result) == 1


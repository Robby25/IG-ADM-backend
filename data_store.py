"""Dummy in-memory data store simulating an AI/LLM service response set."""
import uuid
from datetime import datetime, timedelta
from typing import List
from models import InsightItem


CATEGORIES = [
    "Sentiment", "Summary", "Translation", "Keyword", "Entity",
    "Topic", "Intent", "Recommendation", "Risk", "Trend",
]


def _generate_insights(prompt: str, target_language: str, count: int = 27) -> List[InsightItem]:
    """Generate a deterministic-ish set of dummy insights for a given prompt."""
    insights = []
    base_time = datetime.utcnow()
    for i in range(count):
        category = CATEGORIES[i % len(CATEGORIES)]
        insights.append(
            InsightItem(
                id=str(uuid.uuid4()),
                title=f"{category} Insight #{i + 1} for '{prompt[:20]}'",
                content=(
                    f"This is a generated {category.lower()} insight (#{i + 1}) "
                    f"derived from the prompt '{prompt}', translated to "
                    f"target language '{target_language}'."
                ),
                category=category,
                language=target_language,
                createdAt=(base_time - timedelta(minutes=i * 3)).isoformat() + "Z",
            )
        )
    return insights


# Simple cache so repeated calls with the same contextId return the same dataset
_CONTEXT_STORE: dict[str, List[InsightItem]] = {}


def get_or_create_insights(context_id: str, prompt: str, target_language: str) -> List[InsightItem]:
    if context_id not in _CONTEXT_STORE:
        _CONTEXT_STORE[context_id] = _generate_insights(prompt, target_language)
    return _CONTEXT_STORE[context_id]


def paginate(items: List[InsightItem], page: int, page_size: int):
    total_items = len(items)
    total_pages = max(1, (total_items + page_size - 1) // page_size)
    start = (page - 1) * page_size
    end = start + page_size
    page_items = items[start:end]
    meta = {
        "page": page,
        "pageSize": page_size,
        "totalItems": total_items,
        "totalPages": total_pages,
        "hasNextPage": page < total_pages,
        "hasPreviousPage": page > 1,
    }
    return page_items, meta

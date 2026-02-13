from typing import TypedDict


class BlogState(TypedDict):
    topic: str
    rewritten_query: str  # For the optimized search query
    is_duplicate: bool
    search_results: str
    existing_context: str
    draft: str
    critique: str
    revision_count: int
    human_approved: bool
    human_feedback: str
    status: str

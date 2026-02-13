import glob
import logging
import os

from langchain_core.runnables import RunnableConfig
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db
from app.config import settings

logger = logging.getLogger(__name__)


def duplication_check_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Scans for duplication between the generated draft and existing blog posts.
    """
    logger.info(f"--- Checking for duplication for topic: {state['topic']} ---")

    blog_path = settings.BLOG_REPO_PATH
    posts_path = os.path.join(blog_path, "content", "posts", "**", "*.md")

    existing_files = glob.glob(posts_path, recursive=True)
    existing_contents = []
    existing_paths = []

    for file_path in existing_files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
                # Remove frontmatter for better comparison if possible, but raw content is okay for now
                existing_contents.append(content)
                existing_paths.append(file_path)
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")

    is_duplicate = False
    draft_content = state.get("draft", "")

    if existing_contents and draft_content:
        all_documents = existing_contents + [draft_content]
        tfidf_vectorizer = TfidfVectorizer().fit_transform(all_documents)
        cosine_similarities = cosine_similarity(
            tfidf_vectorizer[-1], tfidf_vectorizer[:-1]
        )

        # User mentioned "over 30% of the content are the same"
        threshold = 0.3
        similar_indices = [
            i for i, score in enumerate(cosine_similarities[0]) if score > threshold
        ]

        if similar_indices:
            is_duplicate = True
            similar_files = [
                os.path.basename(existing_paths[i]) for i in similar_indices
            ]
            logger.warning(f"DUPLICATE DETECTED. Similar files: {similar_files}")

            # Add this info to the critique field to inform the writer
            critique_msg = f"DUPLICATE CONTENT DETECTED. The draft is too similar (>30%) to existing posts: {', '.join(similar_files)}. Please rewrite the draft to be unique."
            state["critique"] = critique_msg

    # If no existing content, we can't check, so assume unique.

    new_state = {**state, "is_duplicate": is_duplicate, "status": "duplication_checked"}

    sync_state_to_db(new_state, config["configurable"]["thread_id"])
    return new_state

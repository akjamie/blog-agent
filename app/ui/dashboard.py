import os
import sys

# Add the project root to sys.path to ensure imports work correctly
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import time  # noqa: E402
import uuid  # noqa: E402

import streamlit as st  # noqa: E402

from app.agent.graph import create_blog_agent  # noqa: E402
from app.db_utils import db_handler  # noqa: E402
from app.logging_config import setup_logging  # noqa: E402
from app.ui.views import render_result_view, render_sidebar  # noqa: E402

# Setup logging at the very beginning
setup_logging()

st.set_page_config(page_title="AI Blog Agent", layout="wide", page_icon="🤖")

# --- Custom CSS for consistent card layout ---
st.markdown(
    """
<style>
    /* Style for the card container */
    .card {
        border: 1px solid #e6e6e6;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 15px;
        height: 200px; /* Fixed height for all cards */
        display: flex;
        flex-direction: column;
        justify-content: space-between; /* Pushes buttons to the bottom */
    }
    /* Style for the card title to handle overflow */
    .card-title {
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        font-size: 1.25rem;
        font-weight: 600;
    }
</style>
""",
    unsafe_allow_html=True,
)


# --- Session State Initialization ---
if "view_thread_id" not in st.session_state:
    st.session_state.view_thread_id = None

# --- Navigation ---
page = render_sidebar()

# --- Page Logic ---

# Detail View (for both New Blog and History)
if st.session_state.view_thread_id:
    if page == "✨ New Blog":
        if st.button("⬅️ Start a New Blog"):
            st.session_state.view_thread_id = None
            st.rerun()
    elif page == "📂 History":
        if st.button("⬅️ Back to History"):
            st.session_state.view_thread_id = None
            st.rerun()

    tid = st.session_state.view_thread_id
    config = {"configurable": {"thread_id": tid}}
    agent = create_blog_agent()
    snapshot = agent.get_state(config)

    if snapshot.values:
        render_result_view(snapshot.values, config)
    else:
        st.warning("Could not load state for this thread.")

# Master/Creation View
else:
    if page == "✨ New Blog":
        st.header("✨ Create New Blog Post")
        with st.form("new_blog_form"):
            topic = st.text_input(
                "Enter a blog topic:", placeholder="e.g., The Future of AI Agents"
            )
            submitted = st.form_submit_button("🚀 Start Generation")

        if submitted and topic:
            thread_id = str(uuid.uuid4())
            st.session_state.view_thread_id = thread_id
            db_handler.upsert_blog(thread_id, {"topic": topic, "status": "started"})
            config = {"configurable": {"thread_id": thread_id}}
            agent = create_blog_agent()
            initial_state = {
                "topic": topic,
                "revision_count": 0,
                "human_approved": False,
                "status": "started",
            }
            with st.spinner("🚀 Agent is working... Please wait."):
                for _ in agent.stream(initial_state, config):
                    pass
            st.rerun()

    elif page == "📂 History":
        st.header("📂 Blog History")
        threads = db_handler.list_threads()
        if not threads:
            st.info("No history found. Create a new blog to get started!")
        else:
            cols = st.columns(3)
            for i, item in enumerate(threads):
                with cols[i % 3]:
                    tid = item["thread_id"]
                    topic = item.get("topic", "Unknown Topic")
                    status = item.get("status", "Unknown")
                    date = item.get("updated_at", "")[:10]

                    st.markdown(
                        f"""
                    <div class="card">
                        <div>
                            <div class="card-title" title="{topic}">{topic}</div>
                            <small>Updated: {date}</small>
                        </div>
                        <div>
                            <p>Status: <strong>{status.upper()}</strong></p>
                        </div>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button(
                            "View / Edit", key=f"view_{tid}", use_container_width=True
                        ):
                            st.session_state.view_thread_id = tid
                            st.rerun()
                    with c2:
                        delete_button = st.popover("Delete", use_container_width=True)
                        with delete_button:
                            st.error("Are you sure?")
                            if st.button(
                                "Confirm Delete",
                                type="primary",
                                key=f"del_confirm_{tid}",
                            ):
                                db_handler.delete_thread(tid)
                                st.success("Deleted.")
                                time.sleep(1)
                                st.rerun()

import datetime
import json
import re

import streamlit as st

from app.agent.graph import create_blog_agent


def strip_frontmatter(markdown_text: str) -> str:
    if not isinstance(markdown_text, str):
        return ""

    text = markdown_text.lstrip().replace("\r\n", "\n")

    # Strip markdown code fences if present (e.g. ```markdown ... ```)
    # Regex to match leading ```(optional lang) and trailing ```
    text = re.sub(r"^```[a-zA-Z0-9]*\n", "", text)
    text = re.sub(r"\n```$", "", text)
    text = text.lstrip()

    delimiter = None
    if text.startswith("---"):
        delimiter = "---"
    elif text.startswith("+++"):
        delimiter = "+++"
    else:
        return text  # Return text if no frontmatter found

    try:
        end_delimiter_pos = text.find(delimiter, len(delimiter))
        if end_delimiter_pos == -1:
            return text
        content_start_pos = end_delimiter_pos + len(delimiter)
        return text[content_start_pos:].lstrip()
    except Exception:
        return text


def render_sidebar():
    with st.sidebar:
        st.title("🤖 AI Blog Agent")
        st.info("Automated research, writing, and publishing workflow.")
        st.divider()
        page = st.radio("Navigation", ["✨ New Blog", "📂 History"], index=0)
        st.divider()
        st.caption(f"v0.3.0 | {datetime.date.today()}")
        return page


def render_result_view(agent_state, config):
    if not agent_state:
        st.warning("No state available.")
        return

    st.header(agent_state.get("topic", "Untitled Blog"))
    status = agent_state.get("status", "Unknown")
    status_color = "blue"
    if status == "published":
        status_color = "green"
    elif "failed" in status:
        status_color = "red"
    elif "human" in status or "approval" in str(config):
        status_color = "orange"
    st.markdown(
        f":{status_color}[Status: **{status.upper()}**] | Revision: {agent_state.get('revision_count', 0)}"
    )

    tab_draft, tab_research, tab_critique = st.tabs(
        ["📄 Draft", "🧠 Research", "🧐 Critique"]
    )

    with tab_draft:
        draft_content = agent_state.get("draft", "*No draft yet*")
        clean_content = strip_frontmatter(draft_content)
        st.markdown(clean_content)
        with st.expander("View Raw Markdown"):
            st.code(draft_content, language="markdown")

    with tab_research:
        st.subheader("Search Results")
        st.text(agent_state.get("search_results", "No search data."))
        st.divider()
        st.subheader("Summary")
        st.markdown(agent_state.get("existing_context", "No summary."))

    with tab_critique:
        critique_str = agent_state.get("critique", "{}")
        try:
            critique = json.loads(critique_str)
            st.json(critique)
        except json.JSONDecodeError:
            st.text(critique_str)

    agent = create_blog_agent()
    snapshot = agent.get_state(config)

    # Show approval form ONLY if the agent is currently interrupted at a breakpoint
    if snapshot.next:
        st.divider()
        st.warning("⚠️ Human Approval Required")
        with st.form(key=f"approval_form_{config['configurable']['thread_id']}"):
            feedback = st.text_area(
                "Your Feedback (leave blank if just approving)",
                "The examples could be clearer.",
            )
            c1, c2 = st.columns(2)
            with c1:
                approve = st.form_submit_button("✅ Approve & Publish")
            with c2:
                reject = st.form_submit_button("❌ Request Changes")

            if approve:
                agent.update_state(config, {"human_approved": True})
                with st.spinner("Publishing..."):
                    # Block and wait for the agent to finish
                    for _ in agent.stream(None, config):
                        pass
                st.success("Blog Published!")
                st.rerun()

            if reject:
                # Pretend reviewer finished and requested revision
                agent.update_state(
                    config,
                    {"human_feedback": feedback, "critique": f"REVISE: {feedback}"},
                    as_node="reviewer",
                )
                with st.spinner("Analyzing feedback and rerunning agent..."):
                    # Block and wait for the agent to finish its revision
                    for _ in agent.stream(None, config):
                        pass
                st.rerun()

    elif status == "published":
        st.success("✅ This blog has been published.")

    # No other message is needed. If it's not published and not at a breakpoint, it means it's done.
    # The user can see the final state and decide what to do next (e.g., manually edit, or just leave it).

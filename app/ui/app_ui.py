import os

import streamlit as st

from app.agent.graph import create_blog_agent

st.set_page_config(page_title="AI Blog Agent", layout="wide")

st.title("🤖 AI Blog Agent")

# Sidebar Configuration
with st.sidebar:
    st.header("Configuration")
    api_key = st.text_input("DeepSeek API Key", type="password")
    if api_key:
        os.environ["DEEPSEEK_API_KEY"] = api_key
    elif "DEEPSEEK_API_KEY" not in os.environ:
        st.warning("Please enter your DeepSeek API Key to proceed.")

    st.divider()
    st.info(
        "This agent researches, writes, checks for duplicates, and critiques blog posts."
    )

# Session State Initialization
if "agent_state" not in st.session_state:
    st.session_state.agent_state = None
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "1"
if "logs" not in st.session_state:
    st.session_state.logs = []
if "config" not in st.session_state:
    st.session_state.config = {"configurable": {"thread_id": "1"}}

# Main Input
topic = st.text_input("Enter a blog topic:", "The Future of AI Agents")

# Initialize Agent
agent = create_blog_agent()

# Load existing state if available
try:
    snapshot = agent.get_state(st.session_state.config)
    if snapshot.values:
        st.session_state.agent_state = snapshot.values
        # Reconstruct logs from state if empty (basic reconstruction)
        if not st.session_state.logs:
            if snapshot.values.get("search_results"):
                st.session_state.logs.append(
                    {
                        "node": "research",
                        "content": snapshot.values.get("search_results"),
                    }
                )
            if snapshot.values.get("existing_context"):
                st.session_state.logs.append(
                    {
                        "node": "research_summary",
                        "content": snapshot.values.get("existing_context"),
                    }
                )
            if snapshot.values.get("draft"):
                st.session_state.logs.append(
                    {"node": "writer", "content": snapshot.values.get("draft")}
                )
            if snapshot.values.get("critique"):
                st.session_state.logs.append(
                    {"node": "reviewer", "content": snapshot.values.get("critique")}
                )

except Exception:
    # State might not exist yet
    pass

if st.button("Start Agent") and topic:
    st.session_state.logs = []

    initial_state = {
        "topic": topic,
        "revision_count": 0,
        "human_approved": False,
        "status": "started",
    }

    with st.status("Agent Working...", expanded=True) as status:
        st.write("Initializing workflow...")
        for event in agent.stream(initial_state, st.session_state.config):
            for node, state in event.items():
                st.write(f"✅ Node **{node}** completed.")

                # Capture useful state info
                if node == "research":
                    st.session_state.logs.append(
                        {"node": "research", "content": state.get("search_results", "")}
                    )
                    st.session_state.logs.append(
                        {
                            "node": "research_summary",
                            "content": state.get("existing_context", ""),
                        }
                    )
                elif node == "writer":
                    st.session_state.logs.append(
                        {"node": "writer", "content": state.get("draft", "")}
                    )
                elif node == "reviewer":
                    st.session_state.logs.append(
                        {"node": "reviewer", "content": state.get("critique", "")}
                    )

    # Reload state to check for interruptions
    snapshot = agent.get_state(st.session_state.config)
    st.session_state.agent_state = snapshot.values
    st.rerun()

# Display Current State
if st.session_state.agent_state:
    state = st.session_state.agent_state

    # Display Logs (Process History)
    with st.expander("📜 Process History", expanded=False):
        for log in st.session_state.logs:
            if log["node"] == "research":
                st.markdown("### 🔍 Search Results")
                st.text(log["content"])
            elif log["node"] == "research_summary":
                st.markdown("### 📝 Research Summary")
                st.markdown(log["content"])
            elif log["node"] == "writer":
                st.markdown("### ✍️ Draft Version")
                st.markdown(log["content"])
            elif log["node"] == "reviewer":
                st.markdown("### 🧐 Critique")
                st.markdown(log["content"])
            st.divider()

    col1, col2 = st.columns([2, 1])

    with col1:
        st.subheader("📝 Latest Draft Content")
        # Use tabs to switch between Rendered Markdown and Raw Markdown
        tab1, tab2 = st.tabs(["Rendered", "Raw"])
        with tab1:
            st.markdown(state.get("draft", "*No draft yet*"))
        with tab2:
            st.code(state.get("draft", "*No draft yet*"), language="markdown")

    with col2:
        st.subheader("🧐 Critique & Status")
        st.info(f"Status: {state.get('status')}")
        st.write(f"Revisions: {state.get('revision_count')}")

        if state.get("critique"):
            with st.expander("Latest Critique", expanded=True):
                st.write(state.get("critique"))

        # Human Approval Flow
        # Re-instantiate agent to get fresh state access
        agent = create_blog_agent()
        snapshot = agent.get_state(st.session_state.config)

        if snapshot.next:
            st.warning("⚠️ Human Approval Required")

            with st.form("approval_form"):
                feedback = st.text_area(
                    "Feedback (Optional)", "Great job, but maybe add more examples."
                )

                c1, c2 = st.columns(2)
                with c1:
                    approve = st.form_submit_button("✅ Approve & Publish")
                with c2:
                    reject = st.form_submit_button("❌ Request Changes")

                if approve:
                    agent.update_state(
                        st.session_state.config,
                        {"human_approved": True},
                        as_node="human_approval",
                    )
                    st.success("Approved! Resuming workflow...")
                    # Continue execution
                    with st.status("Publishing...", expanded=True):
                        for event in agent.stream(None, st.session_state.config):
                            st.write(event)
                    st.rerun()

                if reject:
                    agent.update_state(
                        st.session_state.config,
                        {"human_feedback": feedback, "human_approved": False},
                        as_node="human_approval",
                    )
                    st.error("Feedback sent. Rerunning writer...")
                    # Continue execution (loop back)
                    with st.status("Revising...", expanded=True):
                        for event in agent.stream(None, st.session_state.config):
                            st.write(event)
                    st.rerun()

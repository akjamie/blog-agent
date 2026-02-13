# AI Blog Agent

An automated blog generation agent that researches, writes, reviews, and publishes blog posts.

## Features

- **Automated Research**: Uses search tools to gather context.
- **Drafting**: Generates blog posts using LLMs.
- **Review & Critique**: AI reviewer provides feedback and requests revisions.
- **Human-in-the-loop**: Requires human approval before publishing.
- **Duplicate Detection**: Checks for existing content to avoid duplicates.
- **Streamlit UI**: Interactive dashboard for managing blog generation.

## Process Flow

The blog generation process follows a structured workflow:

1.  **User Input**: The user provides a topic or instruction.
2.  **Query Rewriting**: The input is rewritten to optimize it for search and context gathering.
3.  **Web Search**: The agent searches for multiple resources and selects the top 3 most relevant ones.
4.  **Drafting**: The Writer generates a blog post draft based on the research.
5.  **Critique**: An LLM expert reviews the draft.
    *   If the critique fails, the process returns to the **Writer** with feedback.
6.  **Duplication Check**: The content is checked for plagiarism or self-duplication.
    *   If duplication exceeds 30%, it returns to the **Writer** for revision.
7.  **Human Review**: A human reviews the final draft.
    *   If rejected, it returns to the **Writer** with human comments.
8.  **Publish**: Once approved, the blog post is published.

```mermaid
flowchart TD
    Start["User Input Topic/Instruction"] --> QueryRewriter["Query Rewriter"]
    QueryRewriter --> WebSearch["Web Search (Top 3 Resources)"]
    WebSearch --> Writer["Writer (Drafting)"]
    Writer --> Critique["LLM-Expert Critique"]

    Critique -- "Failed (Critique Comments)" --> Writer
    Critique -- "Passed" --> DuplicationCheck["Duplication Checking"]

    DuplicationCheck -- "Failed (Over 30% Match)" --> Writer
    DuplicationCheck -- "Passed" --> HumanReview["Human Review"]

    HumanReview -- "Rejected (Review Comments)" --> Writer
    HumanReview -- "Approved" --> Publish["Publish"]
```

## Prerequisites

- Python 3.11+
- MongoDB (running locally or accessible via URI)

## Installation

1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   *(Note: If `requirements.txt` is missing, use `pip install .` if `pyproject.toml` is configured, or install dependencies manually)*

3. Create a `.env` file in the root directory with the following variables:
   ```env
   DEEPSEEK_API_KEY=your_key
   # Optional keys depending on tools used
   DASHSCOPE_API_KEY=...
   LANGSMITH_API_KEY=...
   HUGGINGFACEHUB_API_TOKEN=...
   TAVILY_API_KEY=...

   MONGO_URI=mongodb://localhost:27017
   MONGO_DB_NAME=blog_agent_db
   BLOG_REPO_PATH=D:/workbench/blog/akjamie-blog
   LOG_LEVEL=INFO
   ```

## Usage

### Streamlit Dashboard (Recommended)

Run the dashboard to interact with the agent:

```bash
streamlit run app/ui/dashboard.py
```

### CLI

You can also run the agent from the command line:

```bash
python main.py
```

## Project Structure

- `app/agent`: Contains the LangGraph workflow and nodes.
- `app/ui`: Streamlit UI components.
- `app/config.py`: Configuration settings.

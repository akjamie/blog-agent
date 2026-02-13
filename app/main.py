import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.agent.graph import create_blog_agent

app = FastAPI(title="AI Blog Agent API", version="1.0.0")


class BlogRequest(BaseModel):
    topic: str
    thread_id: str = "1"


class BlogResponse(BaseModel):
    status: str
    draft: str = None
    critique: str = None


@app.post("/generate", response_model=BlogResponse)
async def generate_blog(request: BlogRequest):
    """
    Triggers the blog generation agent.
    """
    config = {"configurable": {"thread_id": request.thread_id}}
    agent = create_blog_agent()

    initial_state = {
        "topic": request.topic,
        "revision_count": 0,
        "human_approved": False,
        "status": "started",
    }

    # Run the agent until it hits an interrupt or finishes
    for _ in agent.stream(initial_state, config):
        pass

    # Check current state (it might be paused for approval)
    snapshot = agent.get_state(config)
    current_state = snapshot.values

    return {
        "status": current_state.get("status", "unknown"),
        "draft": current_state.get("draft"),
        "critique": current_state.get("critique"),
    }


@app.post("/approve", response_model=BlogResponse)
async def approve_blog(request: BlogRequest):
    """
    Approves the current draft and triggers publication.
    """
    config = {"configurable": {"thread_id": request.thread_id}}
    agent = create_blog_agent()

    snapshot = agent.get_state(config)
    if not snapshot.next:
        raise HTTPException(
            status_code=400, detail="No pending approval found for this thread."
        )

    agent.update_state(config, {"human_approved": True}, as_node="human_approval")

    # Continue execution
    for _ in agent.stream(None, config):
        pass

    snapshot = agent.get_state(config)
    current_state = snapshot.values

    return {
        "status": current_state.get("status", "unknown"),
        "draft": current_state.get("draft"),
        "critique": current_state.get("critique"),
    }


@app.post("/reject", response_model=BlogResponse)
async def reject_blog(request: BlogRequest, feedback: str):
    """
    Rejects the current draft and requests changes.
    """
    config = {"configurable": {"thread_id": request.thread_id}}
    agent = create_blog_agent()

    snapshot = agent.get_state(config)
    if not snapshot.next:
        raise HTTPException(
            status_code=400, detail="No pending approval found for this thread."
        )

    agent.update_state(
        config,
        {"human_feedback": feedback, "human_approved": False},
        as_node="human_approval",
    )

    # Continue execution
    for _ in agent.stream(None, config):
        pass

    snapshot = agent.get_state(config)
    current_state = snapshot.values

    return {
        "status": current_state.get("status", "unknown"),
        "draft": current_state.get("draft"),
        "critique": current_state.get("critique"),
    }


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

import logging

import requests
from langchain_core.runnables import RunnableConfig

from app.agent.state import BlogState
from app.agent.utils import sync_state_to_db

logger = logging.getLogger("ImageGenerator")


def image_generator_node(state: BlogState, config: RunnableConfig) -> BlogState:
    """
    Generates a cover image for the blog post using a free API (Pollinations.ai).
    """
    topic = state["topic"]
    logger.info(f"--- Generating image for topic: {topic} ---")

    # Construct a prompt for the image
    prompt = f"A professional, modern, and artistic cover image for a technical blog post about {topic}. High quality, abstract, technology-focused."

    # Use Pollinations.ai (Free, no API key required)
    # We encode the prompt into the URL
    encoded_prompt = requests.utils.quote(prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"

    logger.info(f"Image generated: {image_url}")

    new_state = {**state, "image_url": image_url, "status": "image_generated"}

    # Sync to DB
    sync_state_to_db(new_state, config["configurable"]["thread_id"])

    return new_state

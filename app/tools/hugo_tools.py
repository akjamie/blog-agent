import os
import subprocess

from app.config import settings


def save_draft(content: str, topic: str):
    """
    Saves the blog post content to the content/posts directory.
    """
    repo_path = settings.BLOG_REPO_PATH
    # Sanitize title for filename
    filename = (
        topic.lower().replace(" ", "-").replace("/", "-").replace("?", "") + ".md"
    )
    file_path = os.path.join(repo_path, "content", "posts", filename)

    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return file_path


def run_deploy():
    """
    Executes deploy.sh and build_algolia_index.sh.
    """
    repo_path = settings.BLOG_REPO_PATH

    print("--- Running deploy.sh ---")
    deploy_res = subprocess.run(
        ["sh", "deploy.sh"], cwd=repo_path, capture_output=True, text=True
    )
    print(deploy_res.stdout)

    print("--- Running build_algolia_index.sh ---")
    algolia_res = subprocess.run(
        ["sh", "build_algolia_index.sh"], cwd=repo_path, capture_output=True, text=True
    )
    print(algolia_res.stdout)

    return deploy_res.returncode == 0 and algolia_res.returncode == 0

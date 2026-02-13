from typing import Optional

from dotenv import find_dotenv, load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Best Practice: Automatically locate and load .env file from the project root
# This works regardless of where the package is installed (site-packages vs editable)
# as long as the command is run from within the project directory tree.
# find_dotenv() searches for .env in current and parent directories.
load_dotenv(find_dotenv(usecwd=True))


class Settings(BaseSettings):
    DEEPSEEK_API_KEY: Optional[str] = None
    DASHSCOPE_API_KEY: Optional[str] = None
    LANGSMITH_API_KEY: Optional[str] = None
    HUGGINGFACEHUB_API_TOKEN: Optional[str] = None
    TAVILY_API_KEY: Optional[str] = None
    BLOG_REPO_PATH: str = "D:/workbench/blog/akjamie-blog"
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "blog_agent_db"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        # pydantic-settings will still try to read .env if present,
        # but load_dotenv ensures env vars are populated first.
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

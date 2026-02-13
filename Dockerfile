FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PIP_DEFAULT_TIMEOUT=100

WORKDIR /app

# Install system dependencies if needed (e.g., git for some python packages)
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency definition
COPY pyproject.toml requirements.txt ./

# Install dependencies
RUN pip install -r requirements.txt

# Copy source code
COPY . .

# Default command (can be overridden)
CMD ["python", "main.py"]

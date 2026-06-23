FROM python:3.12-slim

WORKDIR /usr/local/src

# System deps for lxml/html parsing (used by pandas.read_html and yfinance)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        g++ \
        libxml2-dev \
        libxslt1-dev \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies first (cache layer)
COPY pyproject.toml .
RUN pip install --no-cache-dir --upgrade pip setuptools && \
    pip install --no-cache-dir .

# Default: interactive shell (overridden by compose command)
CMD ["python", "-m", "trade_agent.cli"]

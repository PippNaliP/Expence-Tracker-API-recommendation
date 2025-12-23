FROM python:3.14-slim

WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files and README
COPY pyproject.toml uv.lock README.md ./

# Install dependencies
RUN uv sync --frozen --no-dev

# Copy application code
COPY . .

# Make start script executable
RUN chmod +x scripts/start.sh

# Expose port
EXPOSE 8000

# Run the application
CMD ["./scripts/start.sh"]


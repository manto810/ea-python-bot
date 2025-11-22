FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Create directories for logs and reports
RUN mkdir -p logs reports

# Set environment variables
ENV PYTHONPATH=/app/src

# Expose port for FastAPI (if used)
EXPOSE 8000

# Default command
CMD ["python", "scripts/run_backtest.py", "--config", "configs/default.yaml"]
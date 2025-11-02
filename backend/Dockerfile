FROM python:3.11-slim AS base

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy Python dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app ./app

# Expose port for Cloud Run
EXPOSE 8080

# The command to run the application.  Uvicorn will listen on port 8080 by default
# for Cloud Run.  When running locally, set --port explicitly in the README.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
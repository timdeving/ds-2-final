# Backend image: the FastAPI app and the Tashkent map (route finding, search).
# The web page runs in its own container: see frontend/Dockerfile.
FROM python:3.11-slim

# Print logs immediately, and don't write .pyc files into the image.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install the libraries first. Docker caches this step, so a code change
# doesn't reinstall them.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY main.py .
COPY src ./src
COPY data/tashkent_map.json.gz ./data/

# The server only reads files, so it doesn't need to run as root.
RUN useradd --create-home app
USER app

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

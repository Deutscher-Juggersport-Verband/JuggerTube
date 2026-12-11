# Eigenes Image für die YouTube-Importer (importer.md). Build-Kontext: dieser Ordner.
#   docker compose run --rm importer python -m importers.youtube_feed
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./importers

USER nobody
CMD ["python", "-m", "importers.youtube_feed"]

FROM node:22-bookworm-slim AS js
FROM python:3.12-slim-bookworm
COPY --from=js /usr/local/bin/node /usr/local/bin/node
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn && node --version && python -m yt_dlp --version
COPY cloud.py .
USER 10001
CMD ["sh","-c","exec gunicorn --bind 0.0.0.0:${PORT:-10000} --workers 1 --threads 3 --timeout 220 cloud:app"]

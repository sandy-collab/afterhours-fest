FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    DATA_DIR=/app/data

WORKDIR /app

COPY main.py index.html script.js styles.css sw.js seed_events.json ./

RUN mkdir -p /app/data && chown -R nobody:nogroup /app

USER nobody
EXPOSE 8000

CMD ["python", "main.py"]

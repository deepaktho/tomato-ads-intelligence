FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/opt/tomato:/opt/tomato/app \
    HOME=/home/appuser

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        nginx \
        ca-certificates \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 appuser && \
    mkdir -p /opt/tomato && \
    chown appuser:appuser /opt/tomato

WORKDIR /opt/tomato

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=1000:1000 . .

RUN sed -i 's/\r$//' scripts/start.sh

USER appuser

# Rebuild DuckDB using the original competition dataset
RUN python scripts/bootstrap_data.py

EXPOSE 7860

CMD ["bash", "scripts/start.sh"]
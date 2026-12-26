#!/usr/bin/env bash

set -Eeuo pipefail

cd /opt/tomato

echo "Validating database..."
python scripts/bootstrap_data.py

echo "Validating Nginx configuration..."
nginx -t -c /opt/tomato/nginx.conf

echo "Starting FastAPI..."

python -m uvicorn ai_analyst.api:app \
    --host 127.0.0.1 \
    --port 8000 &

API_PID=$!

echo "Starting Streamlit..."

python -m streamlit run app/Home.py \
    --server.address 127.0.0.1 \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false &

STREAMLIT_PID=$!

echo "Starting Nginx..."

nginx -c /opt/tomato/nginx.conf \
    -g 'daemon off;' &

NGINX_PID=$!

cleanup() {
    kill "$API_PID" "$STREAMLIT_PID" "$NGINX_PID" \
        2>/dev/null || true
}

trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT

echo "Tomato Ads application started."

wait -n
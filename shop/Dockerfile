FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" "psycopg[binary]" prometheus-client httpx
WORKDIR /shop
COPY . .

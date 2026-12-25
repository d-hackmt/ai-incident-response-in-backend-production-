# One image for the whole shop. Cloud Run picks what to run:
#   shop-api  -> uvicorn api:app       (the default below)
#   payments  -> APP=payments
#   customer-bot -> Cloud Run Job running "python bot.py"
FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" "psycopg[binary]" httpx
WORKDIR /shop
COPY . .
ENV APP=api PORT=8080
CMD uvicorn ${APP}:app --host 0.0.0.0 --port ${PORT} --no-access-log

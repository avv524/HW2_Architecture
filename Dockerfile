FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN apt-get update && apt-get install -y dos2unix \
    && dos2unix scripts/generate.sh \
    && dos2unix scripts/start.sh \
    && chmod +x scripts/generate.sh scripts/start.sh

ENV PYTHONPATH=/app

EXPOSE 8080
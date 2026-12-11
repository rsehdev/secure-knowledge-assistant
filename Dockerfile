FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    HF_HUB_DISABLE_XET=1 \
    HF_HUB_DISABLE_PROGRESS_BARS=1 \
    FASTEMBED_CACHE_PATH=/opt/models \
    INDEX_DIR=/opt/index

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY eval ./eval
COPY data ./data

# Bake the models and the embedding index into the image so start-up is fast and offline.
RUN python -m scripts.prefetch

EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]

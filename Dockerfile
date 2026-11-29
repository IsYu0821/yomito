FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    ARGOS_PACKAGES_DIR=/data/argos \
    NLLB_MODEL_DIR=/data/nllb-200-distilled-1.3B-ct2-int8 \
    HF_HOME=/data/huggingface

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY static ./static
RUN mkdir -p /data/argos /data/huggingface /data/nllb-200-distilled-1.3B-ct2-int8
VOLUME ["/data"]
EXPOSE 8000
CMD ["python", "-m", "app"]

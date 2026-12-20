FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.lock .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.lock \
    && useradd --uid 10001 --create-home appuser \
    && mkdir -p /app/instance \
    && chown -R appuser:appuser /app/instance
COPY app.py .
USER 10001
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]

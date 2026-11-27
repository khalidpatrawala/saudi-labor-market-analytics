FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000 8501
# Default: start the API. docker-compose overrides this per service.
CMD ["uvicorn", "labor_platform.api:app", "--host", "0.0.0.0", "--port", "8000"]

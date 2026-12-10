FROM python:3.13-slim

WORKDIR /app
COPY requirements-api.txt /app/requirements-api.txt
RUN pip install --no-cache-dir -r /app/requirements-api.txt

COPY backend /app/backend
COPY ml /app/ml
COPY models /app/models
COPY data /app/data
COPY scripts /app/scripts
COPY reports /app/reports

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]

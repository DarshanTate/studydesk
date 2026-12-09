FROM python:3.11-slim
WORKDIR /app
ENV PYTHONPATH=/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn","app.main:app","-k","uvicorn_worker.UvicornWorker","-b","0.0.0.0:8000","-w","2"]

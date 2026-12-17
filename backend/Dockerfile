FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m forge
COPY . .
USER forge
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--no-access-log"]

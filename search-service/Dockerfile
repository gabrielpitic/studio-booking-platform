FROM python:3.11-slim

WORKDIR /app

COPY shared/ /app/shared/

COPY search-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY search-service/ .

CMD ["python", "app.py"]

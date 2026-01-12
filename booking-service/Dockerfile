FROM python:3.11-slim

WORKDIR /app

COPY shared/ /app/shared/

COPY booking-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY booking-service/ .

CMD ["python", "app.py"]
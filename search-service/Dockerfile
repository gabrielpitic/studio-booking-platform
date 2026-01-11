FROM python:3.11-slim

WORKDIR /app

# Copy shared code first
COPY shared/ /app/shared/

# Copy service-specific requirements and install
COPY search-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy service code
COPY search-service/ .

EXPOSE 5003

CMD ["python", "app.py"]

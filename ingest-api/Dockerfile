FROM python:3.12-slim

WORKDIR /app

# Prvo samo ovisnosti — bolje koristi Docker cache pri ponovnim buildovima.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

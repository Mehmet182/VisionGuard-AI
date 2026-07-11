FROM python:3.11-slim

# OpenCV için gerekli kütüphaneler
RUN apt-get update && apt-get install -y \
    libgl1 \
    libglib2.0-0 \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Streamlit portu
EXPOSE 8501

CMD ["streamlit", "run", "app.py"]
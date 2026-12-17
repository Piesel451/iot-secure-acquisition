FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl openssl nmap iproute2 mosquitto-clients \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY agent.py .

CMD ["python", "agent.py"]
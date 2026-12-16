FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY assistant/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY rpg_system /app/rpg_system
COPY assistant /app
RUN mkdir -p /var/log/rpg
CMD ["python", "main.py"]

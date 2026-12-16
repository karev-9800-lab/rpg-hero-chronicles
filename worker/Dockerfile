FROM python:3.11-slim
WORKDIR /app
COPY worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY rpg_system /app/rpg_system
COPY scripts /app/scripts
ENV PYTHONPATH=/app
CMD ["python", "rpg_system/scheduler.py"]

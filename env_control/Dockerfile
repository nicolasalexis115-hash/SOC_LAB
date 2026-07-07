FROM python:3.9-slim
WORKDIR /app

# Install Docker CLI so it can control the host Docker engine
RUN apt-get update && apt-get install -y docker.io && rm -rf /var/lib/apt/lists/*
RUN pip install flask

COPY app.py .
CMD ["python", "-u", "app.py"]
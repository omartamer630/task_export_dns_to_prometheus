FROM python:3.12-slim

WORKDIR /app

# Install ping (iputils-ping)
RUN apt-get update && apt-get install -y iputils-ping && rm -rf /var/lib/apt/lists/*

COPY . /app

RUN pip install -r requirements.txt

EXPOSE 8000

CMD ["python", "router_exporter.py"]

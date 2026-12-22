FROM python:3.12-slim

WORKDIR /app
COPY . /app

ENV PORT=8080
EXPOSE 8080

CMD ["sh", "-c", "python server.py --host 0.0.0.0 --port ${PORT}"]

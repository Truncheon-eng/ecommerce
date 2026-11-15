FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# TODO: убрать init-db, когда добавлю необходимой функционал для создания продуктов
CMD ["sh", "-c", "flask --app wsgi:app init-db && exec gunicorn -w 2 -b 0.0.0.0:8000 wsgi:app"]

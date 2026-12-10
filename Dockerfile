FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["sh", "-c", "flask --app \"app:create_app(config_name='production')\" db upgrade && exec gunicorn --bind \"0.0.0.0:${PORT:-8000}\" \"app:create_app(config_name='production')\""]

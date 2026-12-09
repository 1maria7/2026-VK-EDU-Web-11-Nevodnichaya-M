FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN python -m pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p media static

EXPOSE 8001

CMD ["gunicorn", "-c", "conf/gunicorn.py", "application.wsgi:application"]
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ADMIN_URL est obligatoire : valeur factice, limitée à cette commande de build
RUN ADMIN_URL=build-only/ python manage.py collectstatic --noinput

CMD ["gunicorn", "blog.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]

# Ejemplo mínimo — ajustar runtime/deps al stack del proyecto.
# Preferí digests o tags mayores pinneados en producción.

FROM python:3.11-alpine AS runtime

WORKDIR /app

RUN apk add --no-cache libpq || true

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY ./src ./src

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["python", "src/main.py"]

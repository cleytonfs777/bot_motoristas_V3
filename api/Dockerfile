FROM python:3.11-slim

# Proxy passado na build
ARG http_proxy
ARG https_proxy

# Exporta para dentro do container
ENV http_proxy=$http_proxy
ENV https_proxy=$https_proxy

# Evita .pyc e garante flush de stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# SQLite vem por padrão na imagem Python

WORKDIR /app

# Instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia a aplicação
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
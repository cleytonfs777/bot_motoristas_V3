FROM python:3.11-slim

# Configurações de proxy corretas
ENV http_proxy=http://proxymg.prodemge.gov.br:8080
ENV https_proxy=http://proxymg.prodemge.gov.br:8080

# Configura proxy para APT e pip
ENV http_proxy=http://proxymg.prodemge.gov.br:8080
ENV https_proxy=http://proxymg.prodemge.gov.br:8080

# Configura proxy para APT especificamente
RUN echo 'Acquire::http::Proxy "http://proxymg.prodemge.gov.br:8080";' > /etc/apt/apt.conf

# Atualiza e instala dependências do sistema
RUN apt-get update --fix-missing && \
    apt-get install -y --no-install-recommends \
        s3270 lsof netcat-openbsd && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# Cria diretório de trabalho
WORKDIR /app

# Copia requirements e instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante dos arquivos
COPY . .

# Torna o script de espera executável
RUN chmod +x wait-for-api.py

# Comando padrão - aguarda API antes de executar o bot
CMD ["python", "wait-for-api.py"]
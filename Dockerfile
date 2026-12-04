# Imagem oficial e enxuta do Python
FROM python:3.12-slim

# Boas práticas: sem arquivos .pyc e logs sem buffer (aparecem na hora no "docker logs")
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Instala as dependências primeiro (aproveita o cache do Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o restante do código
COPY . .

# DevSecOps: o container NÃO roda como root
RUN useradd --create-home --uid 1000 medcontrol \
    && mkdir -p /app/data /app/logs \
    && chown -R medcontrol:medcontrol /app/data /app/logs
USER medcontrol

# 8501 = interface web (Streamlit) | 8000 = métricas para o Prometheus (/metrics)
EXPOSE 8501 8000

# Health check: o Docker marca o container como "unhealthy" se o app parar de responder
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

# Sobe o /metrics e depois a interface web
CMD ["python", "iniciar.py"]

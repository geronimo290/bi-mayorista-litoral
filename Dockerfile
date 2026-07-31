# 1. Imagen base oficial y liviana
FROM python:3.11-slim

# 2. Configuraciones de entorno para Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Definimos la ruta de los datos como variable de entorno (modificable desde afuera)
ENV DATA_PATH="data/processed/mayorista_litoral.parquet"

# 4. CREACIÓN DE USUARIO NO-ROOT (Seguridad)
# Creamos un usuario llamado 'appuser' sin contraseña y sin acceso a carpetas del sistema
RUN adduser --disabled-password --gecos "" appuser

# 5. Directorio de trabajo
WORKDIR /app

# 6. Instalar dependencias
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copiar el código de la app
COPY . .

# 8. PERMISOS: Le damos propiedad de la carpeta /app al nuevo usuario 'appuser'
RUN chown -R appuser:appuser /app

# 9. De acá en adelante, Docker deja de ser root y pasa a ser 'appuser'
USER appuser

# 10. Exponer puerto y arrancar
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
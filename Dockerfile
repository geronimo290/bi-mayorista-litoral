# 1. Imagen base oficial y liviana
FROM python:3.11-slim

# 2. Configuraciones de entorno para Python
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Directorio de trabajo en el contenedor
WORKDIR /app

# 4. Copiar solo el requirements primero (aprovecha el caché de Docker si no sumás librerías)
COPY requirements.txt .

# 5. Instalar dependencias sin guardar caché inútil
RUN pip install --no-cache-dir -r requirements.txt

# 6. Copiar el resto del código y el archivo .parquet
COPY . .

# 7. Exponer el puerto por defecto de Streamlit
EXPOSE 8501

# 8. Comando para levantar la aplicación
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
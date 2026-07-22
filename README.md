# SCORING V2

Este es el backend de SCORING V2, desarrollado con **FastAPI**.

## Requisitos Previos
- Python 3.8+
- Entorno virtual (recomendado)

## Instalación y Ejecución

1. Clonar el repositorio:
   ```bash
   git clone <URL_DEL_REPOSITORIO>
   cd SCORINGV2
   ```

2. Crear y activar el entorno virtual (opcional pero recomendado):
   ```bash
   python -m venv venv
   # En Windows:
   venv\Scripts\activate
   # En Linux/Mac:
   source venv/bin/activate
   ```

3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

4. Ejecutar la aplicación:
   ```bash
   python run.py
   ```
   *La API estará disponible en `http://localhost:8000` (o el puerto configurado en run.py).*

## Estructura del Proyecto
- `app/`: Contiene la lógica principal de la aplicación, autenticación y rutas.
- `database/`: Modelos y conexión a la base de datos.
- `scoring/`: Lógica específica de scoring.
- `tests/`: Pruebas de la aplicación.
- `requirements.txt`: Dependencias del proyecto.
- `run.py`: Script para iniciar el servidor.

## Documentación de la API
Una vez que el servidor esté en ejecución, puedes acceder a la documentación interactiva de la API en:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

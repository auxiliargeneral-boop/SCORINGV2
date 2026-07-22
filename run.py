import os
import sys
import subprocess

def install_dependencies():
    """Verifica si las dependencias requeridas están instaladas, de lo contrario las instala."""
    print("Verificando dependencias...")
    try:
        import fastapi
        import uvicorn
        import pydantic
        print("Dependencias verificadas satisfactoriamente.")
    except ImportError:
        print("Instalando dependencias desde requirements.txt...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
            print("Dependencias instaladas exitosamente.")
        except Exception as e:
            print(f"Error al instalar dependencias: {e}")
            sys.exit(1)

def main():
    # 1. Asegurar dependencias
    install_dependencies()

    # 2. Agregar directorio de trabajo actual al PATH de python
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)

    # 3. Inicializar base de datos local SQLite y sembrar datos de prueba
    print("Inicializando base de datos local SQLite...")
    try:
        from database.db_manager import init_db
        init_db()
    except Exception as e:
        print(f"Error al inicializar la base de datos: {e}")
        sys.exit(1)

    # 4. Iniciar servidor de desarrollo Uvicorn
    print("Iniciando servidor de desarrollo en http://127.0.0.1:8000 ...")
    try:
        import uvicorn
        # Lanzar uvicorn de manera integrada en el puerto 8000
        uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
    except KeyboardInterrupt:
        print("\nServidor detenido por el usuario.")
    except Exception as e:
        print(f"Error al iniciar el servidor: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

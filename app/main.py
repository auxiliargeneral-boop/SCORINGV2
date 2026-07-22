import os
from fastapi import FastAPI, HTTPException, status, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict
import uvicorn

from database import db_manager
from scoring import scoring_engine

# Resolver rutas absolutas
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

app = FastAPI(
    title="Scoring Coobelmira - Sistema de Análisis de Riesgo de Crédito",
    description="API REST modular para el análisis de riesgo de crédito según normas de la Supersolidaria de Colombia. Desarrollado para Coobelmira.",
    version="2.0.0"
)

# Inicializar Base de Datos en el arranque de la aplicación
@app.on_event("startup")
def startup_event():
    db_manager.init_db()

# Montar archivos estáticos de forma segura
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Modelos Pydantic para validación de entrada
class AsociadoCreate(BaseModel):
    cedula: str = Field(..., example="12345678", min_length=5, max_length=20)
    nombre: str = Field(..., example="Constanza Gómez", min_length=2, max_length=100)
    aportes_sociales: float = Field(..., example=5000000.0, ge=0)
    ingresos: float = Field(..., example=3500000.0, ge=0)
    egresos: float = Field(..., example=1200000.0, ge=0)
    antiguedad_meses: int = Field(..., example=24, ge=0)
    autorizacion_habeas_data: bool = Field(..., example=True)
    estado_sarlaft: str = Field(..., example="APROBADO")
    score_datacredito: int = Field(600, example=720, ge=150, le=950)

    @validator("estado_sarlaft")
    def validate_sarlaft(cls, v):
        allowed = ["APROBADO", "SOSPECHOSO", "RESTRIC_LIST"]
        val = v.upper()
        if val not in allowed:
            raise ValueError(f"Estado SARLAFT inválido. Debe ser uno de: {', '.join(allowed)}")
        return val

class SolicitudCreate(BaseModel):
    cedula: str = Field(..., example="101010")
    monto_solicitado: float = Field(..., example=12000000.0, gt=0)
    plazo_meses: int = Field(..., example=36, gt=0)
    tipo_credito: str = Field(..., example="consumo")

    @validator("tipo_credito")
    def validate_tipo_credito(cls, v):
        allowed = ["consumo", "vivienda", "microcredito", "creacion_propia"]
        val = v.lower()
        if val not in allowed:
            raise ValueError(f"Tipo de crédito inválido. Debe ser uno de: {', '.join(allowed)}")
        return val

# --- ENDPOINTS ---

@app.get("/")
def get_home():
    """Sirve la página web del analista de cartera."""
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Interfaz no encontrada. La API está ejecutándose normalmente.", "docs": "/docs"}

@app.get("/api/asociados/{cedula}", response_model=Dict)
def query_asociado(cedula: str):
    """Consulta los datos de un asociado por número de cédula de forma segura."""
    asociado = db_manager.get_asociado(cedula)
    if not asociado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró ningún asociado registrado con la Cédula: {cedula}"
        )
    return asociado

@app.post("/api/asociados", status_code=status.HTTP_201_CREATED)
def register_asociado(asociado: AsociadoCreate):
    """Registra un nuevo asociado en Coobelmira."""
    success = db_manager.create_asociado(asociado.dict())
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al registrar asociado. Posiblemente la cédula '{asociado.cedula}' ya existe."
        )
    return {"message": "Asociado registrado exitosamente.", "cedula": asociado.cedula}

@app.post("/api/solicitudes")
def analyze_and_create_solicitud(solicitud: SolicitudCreate):
    """
    Crea una nueva solicitud de crédito, ejecuta el motor de scoring regulatorio/financiero SARC,
    guarda el resultado en la base de datos y lo retorna con el desglose del score.
    """
    # 1. Verificar existencia del asociado
    asociado = db_manager.get_asociado(solicitud.cedula)
    if not asociado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se puede radicar la solicitud. El asociado con Cédula '{solicitud.cedula}' no está registrado."
        )

    # 2. Registrar la solicitud en la BD
    solicitud_id = db_manager.create_solicitud(
        asociado_id=solicitud.cedula,
        monto=solicitud.monto_solicitado,
        plazo=solicitud.plazo_meses,
        tipo=solicitud.tipo_credito
    )
    if not solicitud_id:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error interno al registrar la solicitud de crédito en el sistema."
        )

    # 3. Correr el motor de scoring
    analisis = scoring_engine.evaluar_scoring(
        asociado=asociado,
        monto=solicitud.monto_solicitado,
        plazo_meses=solicitud.plazo_meses,
        tipo_credito=solicitud.tipo_credito
    )

    # 4. Guardar los resultados en la BD
    db_manager.save_scoring_resultado(
        solicitud_id=solicitud_id,
        score=analisis["puntaje_score"],
        cp=analisis["capacidad_pago"],
        riesgo=analisis["nivel_riesgo"],
        estado=analisis["estado_aprobacion"]
    )

    return {
        "solicitud_id": solicitud_id,
        "asociado": {
            "cedula": asociado["cedula"],
            "nombre": asociado["nombre"],
            "aportes_sociales": asociado["aportes_sociales"],
            "ingresos": asociado["ingresos"],
            "egresos": asociado["egresos"],
            "antiguedad_meses": asociado["antiguedad_meses"],
            "autorizacion_habeas_data": bool(asociado["autorizacion_habeas_data"]),
            "estado_sarlaft": asociado["estado_sarlaft"],
            "score_datacredito": asociado["score_datacredito"]
        },
        "analisis": analisis
    }

@app.get("/api/asociados/{cedula}/historial", response_model=List[Dict])
def get_historial(cedula: str):
    """Consulta el historial de solicitudes y scores arrojados de un deudor."""
    asociado = db_manager.get_asociado(cedula)
    if not asociado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró ningún asociado registrado con la Cédula: {cedula}"
        )

    historial = db_manager.get_historial_creditos(cedula)
    return historial

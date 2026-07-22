import math
from typing import Dict, Tuple


def calcular_cuota_estimada(monto: float, plazo_meses: int) -> float:
    """
    Calcula la cuota estimada lineal (capital neto sin tasa de interés).
    """
    if plazo_meses <= 0:
        return monto / 1
    return round(monto / plazo_meses, 2)


def evaluar_scoring(asociado: Dict, monto: float, plazo_meses: int, tipo_credito: str) -> Dict:
    """
    Ejecuta el motor de reglas de scoring financiero y regulatorio SARC - Coobelmira.
    Ponderadores: Reciprocidad 25% (250 pts), Capacidad de Pago 35% (350 pts),
                  Antigüedad 15% (150 pts), Calificación Datacrédito 25% (250 pts).
    Retorna un diccionario con el detalle completo del cálculo, puntajes, riesgo y estado final.
    """
    # 1. VALIDACIONES DE LEY (HABEAS DATA Y SARLAFT)

    # Validación Habeas Data (Leyes 1266 de 2008 y 1581 de 2012)
    habeas_data_autorizado = bool(asociado.get("autorizacion_habeas_data", 0))
    if not habeas_data_autorizado:
        return {
            "puntaje_score": 0,
            "capacidad_pago": 0.0,
            "nivel_riesgo": "E",
            "estado_aprobacion": "Rechazado",
            "cuota_estimada": 0.0,
            "subscores": {
                "reciprocidad": 0,
                "capacidad": 0,
                "antiguedad": 0,
                "datacredito": 0
            },
            "observaciones": "RECHAZO REGULATORIO: El asociado no ha autorizado la consulta y reporte en centrales de riesgo ni el tratamiento de datos personales (Habeas Data)."
        }

    # Validación SARLAFT (Listas restrictivas y vinculación LA/FT)
    estado_sarlaft = asociado.get("estado_sarlaft", "APROBADO").upper()
    if estado_sarlaft != "APROBADO":
        return {
            "puntaje_score": 0,
            "capacidad_pago": 0.0,
            "nivel_riesgo": "E",
            "estado_aprobacion": "Rechazado",
            "cuota_estimada": 0.0,
            "subscores": {
                "reciprocidad": 0,
                "capacidad": 0,
                "antiguedad": 0,
                "datacredito": 0
            },
            "observaciones": f"RECHAZO SARLAFT: Bloqueo de seguridad preventivo. El asociado se encuentra en un estado regulatorio de alerta ({estado_sarlaft})."
        }

    # 2. CÁLCULO DE CUOTA Y CAPACIDAD DE PAGO
    cuota_estimada = calcular_cuota_estimada(monto, plazo_meses)

    ingresos = asociado.get("ingresos", 0.0)
    egresos = asociado.get("egresos", 0.0)
    disponibilidad = ingresos - egresos

    if cuota_estimada <= 0:
        rcp = 0.0
    else:
        rcp = round(disponibilidad / cuota_estimada, 2)

    # 3. EVALUACIÓN Y PONDERADORES DE SCORING (0 A 1000 PUNTOS)

    # A. Reciprocidad (Aportes Sociales / Monto Solicitado) - Peso 25% (Max 250 pts)
    aportes = asociado.get("aportes_sociales", 0.0)
    ratio_reciprocidad = aportes / monto if monto > 0 else 0.0

    if ratio_reciprocidad >= 1.00:
        score_reciprocidad = 250
    elif ratio_reciprocidad >= 0.50:
        score_reciprocidad = 190
    elif ratio_reciprocidad >= 0.20:
        score_reciprocidad = 110
    elif ratio_reciprocidad >= 0.10:
        score_reciprocidad = 40
    else:
        score_reciprocidad = 0

    # B. Capacidad de Pago (RCP = Disponibilidad / Cuota) - Peso 35% (Max 350 pts)
    if rcp >= 2.00:
        score_capacidad = 350
    elif rcp >= 1.50:
        score_capacidad = 270
    elif rcp >= 1.20:
        score_capacidad = 190
    elif rcp >= 1.00:
        score_capacidad = 80  # Penalización SARC por estar muy ajustado
    else:
        score_capacidad = 0

    # C. Estabilidad/Antigüedad del Asociado - Peso 15% (Max 150 pts)
    antiguedad = asociado.get("antiguedad_meses", 0)
    if antiguedad >= 60:
        score_antiguedad = 150
    elif antiguedad >= 36:
        score_antiguedad = 110
    elif antiguedad >= 12:
        score_antiguedad = 75
    elif antiguedad >= 6:
        score_antiguedad = 35
    else:
        score_antiguedad = 10

    # D. Calificación Datacrédito - Peso 25% (Max 250 pts)
    # Escala de calificación: 150 a 950. Valores estándar de Datacrédito Colombia.
    score_datacredito_raw = int(asociado.get("score_datacredito", 600))

    if score_datacredito_raw >= 750:
        score_datacredito = 250   # Excelente: riesgo muy bajo
    elif score_datacredito_raw >= 650:
        score_datacredito = 200   # Bueno: riesgo moderado-bajo
    elif score_datacredito_raw >= 580:
        score_datacredito = 150   # Aceptable: riesgo moderado
    elif score_datacredito_raw >= 400:
        score_datacredito = 80    # Bajo: riesgo significativo
    else:
        score_datacredito = 0     # Riesgo alto / Sin historial positivo

    # Calificación legible de Datacrédito
    if score_datacredito_raw >= 750:
        descripcion_datacredito = "Excelente"
    elif score_datacredito_raw >= 650:
        descripcion_datacredito = "Bueno"
    elif score_datacredito_raw >= 580:
        descripcion_datacredito = "Aceptable"
    elif score_datacredito_raw >= 400:
        descripcion_datacredito = "Bajo"
    else:
        descripcion_datacredito = "Riesgo Alto"

    # Puntaje Total (máximo 1000 pts)
    total_score = score_reciprocidad + score_capacidad + score_antiguedad + score_datacredito

    # 4. CLASIFICACIÓN DE CATEGORÍA DE RIESGO DE LA SUPERSOLIDARIA
    if total_score >= 800:
        nivel_riesgo = "A"  # Riesgo Normal
    elif total_score >= 650:
        nivel_riesgo = "B"  # Riesgo Aceptable
    elif total_score >= 500:
        nivel_riesgo = "C"  # Riesgo Apreciable
    elif total_score >= 350:
        nivel_riesgo = "D"  # Riesgo Significativo
    else:
        nivel_riesgo = "E"  # Riesgo de Incobrabilidad

    # 5. DETERMINACIÓN DEL ESTADO DE APROBACIÓN
    observaciones = ""
    if rcp < 1.00:
        estado_aprobacion = "Rechazado"
        observaciones = "Rechazado automáticamente por insolvencia: La cuota estimada del crédito supera los ingresos libres del asociado."
    elif nivel_riesgo == "E":
        estado_aprobacion = "Rechazado"
        observaciones = "Rechazado por puntaje de scoring extremadamente bajo (Riesgo E)."
    elif nivel_riesgo in ("C", "D"):
        estado_aprobacion = "Requiere Codeudor"
        observaciones = f"Nivel de riesgo {nivel_riesgo}. Requiere el respaldo de un codeudor solidario con solvencia e ingresos demostrables."
    elif nivel_riesgo == "B":
        if rcp < 1.20:
            estado_aprobacion = "Requiere Codeudor"
            observaciones = "Riesgo aceptable pero capacidad de pago muy ajustada (< 1.2). Requiere codeudor solidario."
        else:
            estado_aprobacion = "Aprobado"
            observaciones = "Aprobado. Perfil aceptable que cumple satisfactoriamente los criterios del SARC."
    else:  # Nivel de riesgo A
        if rcp < 1.20:
            estado_aprobacion = "Requiere Codeudor"
            observaciones = "Puntaje excelente pero capacidad de pago ajustada. Se solicita codeudor por liquidez."
        else:
            estado_aprobacion = "Aprobado"
            observaciones = "Aprobado. Asociado con excelente perfil financiero y reciprocidad óptima en Coobelmira."

    return {
        "puntaje_score": total_score,
        "capacidad_pago": rcp,
        "nivel_riesgo": nivel_riesgo,
        "estado_aprobacion": estado_aprobacion,
        "cuota_estimada": round(cuota_estimada, 2),
        "subscores": {
            "reciprocidad": score_reciprocidad,
            "capacidad": score_capacidad,
            "antiguedad": score_antiguedad,
            "datacredito": score_datacredito
        },
        "datacredito_info": {
            "puntaje_raw": score_datacredito_raw,
            "descripcion": descripcion_datacredito
        },
        "observaciones": observaciones
    }

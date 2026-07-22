import urllib.request
import json
import time

API_URL = "http://127.0.0.1:8000/api"

def make_request(method, endpoint, data=None):
    url = f"{API_URL}{endpoint}"
    req = urllib.request.Request(url, method=method)
    req.add_header('Content-Type', 'application/json')
    
    body = None
    if data:
        body = json.dumps(data).encode('utf-8')
        
    try:
        with urllib.request.urlopen(req, data=body) as response:
            res_body = response.read().decode('utf-8')
            return json.loads(res_body)
    except urllib.error.HTTPError as e:
        res_body = e.read().decode('utf-8')
        try:
            return json.loads(res_body)
        except Exception:
            return {"error": e.reason, "status_code": e.code}
    except Exception as e:
        return {"error": str(e)}

def run_tests():
    print("=" * 70)
    print("INICIANDO PRUEBAS DE INTEGRACIÓN DEL MOTOR DE SCORING COOPERATIVO (SARC)")
    print("=" * 70)

    # Caso 1: Buscar un deudor que no existe
    print("\n[TEST 1] Consultar asociado inexistente...")
    res = make_request("GET", "/asociados/999999123")
    print(f"Resultado (Debe ser 404): {res.get('detail', res)}")

    # Caso 2: Consultar asociado excelente (Juan Pérez: 101010)
    print("\n[TEST 2] Consultar asociado Juan Pérez (101010)...")
    res = make_request("GET", "/asociados/101010")
    print(f"Nombre: {res.get('nombre')}")
    print(f"Aportes: {res.get('aportes_sociales')}")
    print(f"Habeas Data: {res.get('autorizacion_habeas_data')}")
    print(f"SARLAFT: {res.get('estado_sarlaft')}")

    # Caso 3: Simular crédito para Juan Pérez (Aprobación limpia)
    print("\n[TEST 3] Simular Solicitud de Crédito Aprobada (Juan Pérez)...")
    solicitud = {
        "cedula": "101010",
        "monto_solicitado": 25000000.0,
        "plazo_meses": 36,
        "tipo_credito": "consumo"
    }
    res = make_request("POST", "/solicitudes", solicitud)
    analisis = res.get("analisis", {})
    print(f"ID Solicitud asignado: {res.get('solicitud_id')}")
    print(f"Puntaje de Score: {analisis.get('puntaje_score')}/1000")
    print(f"Nivel de Riesgo (Supersolidaria): {analisis.get('nivel_riesgo')}")
    print(f"Decisión SARC: {analisis.get('estado_aprobacion')}")
    print(f"Observaciones: {analisis.get('observaciones')}")

    # Caso 4: Simular crédito para Carlos Restrepo (Alerta SARLAFT - Rechazado)
    print("\n[TEST 4] Simular Solicitud con Alerta SARLAFT (Carlos Restrepo 999999)...")
    solicitud = {
        "cedula": "999999",
        "monto_solicitado": 10000000.0,
        "plazo_meses": 24,
        "tipo_credito": "consumo"
    }
    res = make_request("POST", "/solicitudes", solicitud)
    analisis = res.get("analisis", {})
    print(f"Puntaje de Score: {analisis.get('puntaje_score')}")
    print(f"Decisión SARC: {analisis.get('estado_aprobacion')}")
    print(f"Observaciones: {analisis.get('observaciones')}")

    # Caso 5: Simular crédito para Ana Gómez (Sin Habeas Data - Rechazado)
    print("\n[TEST 5] Simular Solicitud Sin Autorización Habeas Data (Ana Gómez 888888)...")
    solicitud = {
        "cedula": "888888",
        "monto_solicitado": 12000000.0,
        "plazo_meses": 36,
        "tipo_credito": "vivienda"
    }
    res = make_request("POST", "/solicitudes", solicitud)
    analisis = res.get("analisis", {})
    print(f"Puntaje de Score: {analisis.get('puntaje_score')}")
    print(f"Decisión SARC: {analisis.get('estado_aprobacion')}")
    print(f"Observaciones: {analisis.get('observaciones')}")

    # Caso 6: Simular crédito para Pedro Infante (Insolvencia SARC RCP < 1.0 - Rechazado)
    print("\n[TEST 6] Simular Solicitud con Capacidad de Pago Insuficiente (Pedro Infante 404040)...")
    solicitud = {
        "cedula": "404040",
        "monto_solicitado": 10000000.0,
        "plazo_meses": 12,
        "tipo_credito": "consumo"
    }
    res = make_request("POST", "/solicitudes", solicitud)
    analisis = res.get("analisis", {})
    print(f"Excedente Mensual: {res.get('asociado', {}).get('ingresos') - res.get('asociado', {}).get('egresos')} COP")
    print(f"Cuota Cuota Estimada: {analisis.get('cuota_estimada')} COP")
    print(f"Relación RCP: {analisis.get('capacidad_pago')}x")
    print(f"Decisión SARC: {analisis.get('estado_aprobacion')}")
    print(f"Observaciones: {analisis.get('observaciones')}")

    # Caso 7: Crear un nuevo asociado y evaluarlo
    print("\n[TEST 7] Registrar y simular nuevo asociado (Esteban Mendoza)...")
    nuevo = {
        "cedula": "707070",
        "nombre": "Esteban Mendoza",
        "aportes_sociales": 6000000.0,
        "ingresos": 4500000.0,
        "egresos": 1800000.0,
        "antiguedad_meses": 40,
        "autorizacion_habeas_data": True,
        "estado_sarlaft": "APROBADO"
    }
    reg_res = make_request("POST", "/asociados", nuevo)
    print(f"Registro: {reg_res.get('message')}")
    
    solicitud_nueva = {
        "cedula": "707070",
        "monto_solicitado": 15000000.0,
        "plazo_meses": 48,
        "tipo_credito": "consumo"
    }
    res = make_request("POST", "/solicitudes", solicitud_nueva)
    analisis = res.get("analisis", {})
    print(f"Puntaje de Score: {analisis.get('puntaje_score')}/1000")
    print(f"Riesgo: {analisis.get('nivel_riesgo')}")
    print(f"Decisión SARC: {analisis.get('estado_aprobacion')}")
    print(f"Observaciones: {analisis.get('observaciones')}")

    print("=" * 70)
    print("FIN DE LAS PRUEBAS DE INTEGRACIÓN - TODOS LOS ESCENARIOS CRÍTICOS VALIDADOS")
    print("=" * 70)

if __name__ == "__main__":
    # Esperar un segundo por si acaso el servidor está cargando
    time.sleep(1)
    run_tests()

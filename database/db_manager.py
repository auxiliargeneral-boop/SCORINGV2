import sqlite3
import os
from typing import Dict, List, Optional, Tuple

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cooperativa.db")

def get_db_connection() -> sqlite3.Connection:
    """Establece una conexión con la base de datos SQLite con soporte para diccionarios."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Inicializa la base de datos SQLite con el esquema de tablas y datos semilla."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Tabla de asociados en SQLite
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS asociados (
        cedula TEXT PRIMARY KEY,
        nombre TEXT NOT NULL,
        aportes_sociales REAL NOT NULL DEFAULT 0.0 CHECK (aportes_sociales >= 0),
        ingresos REAL NOT NULL DEFAULT 0.0 CHECK (ingresos >= 0),
        egresos REAL NOT NULL DEFAULT 0.0 CHECK (egresos >= 0),
        antiguedad_meses INTEGER NOT NULL DEFAULT 0 CHECK (antiguedad_meses >= 0),
        autorizacion_habeas_data INTEGER NOT NULL DEFAULT 0 CHECK (autorizacion_habeas_data IN (0, 1)),
        estado_sarlaft TEXT NOT NULL DEFAULT 'APROBADO' CHECK (estado_sarlaft IN ('APROBADO', 'SOSPECHOSO', 'RESTRIC_LIST')),
        score_datacredito INTEGER NOT NULL DEFAULT 600 CHECK (score_datacredito BETWEEN 150 AND 950),
        fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Tabla de solicitudes de crédito en SQLite
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS solicitudes_credito (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        asociado_id TEXT NOT NULL,
        monto_solicitado REAL NOT NULL CHECK (monto_solicitado > 0),
        plazo_meses INTEGER NOT NULL CHECK (plazo_meses > 0),
        tipo_credito TEXT NOT NULL CHECK (tipo_credito IN ('consumo', 'vivienda', 'microcredito', 'creacion_propia')),
        fecha_solicitud TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (asociado_id) REFERENCES asociados(cedula) ON DELETE CASCADE
    );
    """)

    # Tabla de resultados de scoring en SQLite
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scoring_resultados (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        solicitud_id INTEGER NOT NULL UNIQUE,
        puntaje_score INTEGER NOT NULL CHECK (puntaje_score BETWEEN 0 AND 1000),
        capacidad_pago REAL NOT NULL,
        nivel_riesgo TEXT NOT NULL CHECK (nivel_riesgo IN ('A', 'B', 'C', 'D', 'E')),
        estado_aprobacion TEXT NOT NULL CHECK (estado_aprobacion IN ('Aprobado', 'Requiere Codeudor', 'Rechazado')),
        fecha_calculo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (solicitud_id) REFERENCES solicitudes_credito(id) ON DELETE CASCADE
    );
    """)

    # Índices optimizadores
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_asociados_cedula ON asociados(cedula);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_solicitudes_asociado ON solicitudes_credito(asociado_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_scoring_solicitud ON scoring_resultados(solicitud_id);")

    # Sembrar datos iniciales si la tabla de asociados está vacía
    cursor.execute("SELECT COUNT(*) FROM asociados")
    if cursor.fetchone()[0] == 0:
        seed_data = [
            # Caso 1: Aprobado Limpio (Cat A) - Juan Pérez. Aportes altos, ingresos sólidos, Habeas Data firmado, SARLAFT OK, Datacrédito 850.
            ("101010", "Juan Pérez (Perfil Excelente)", 15000000.0, 6000000.0, 2000000.0, 72, 1, "APROBADO", 850),
            # Caso 2: Alerta SARLAFT (Cat E - Rechazado) - Carlos Restrepo. Listas restrictivas, Datacrédito 580.
            ("999999", "Carlos Restrepo (Alerta SARLAFT)", 2000000.0, 4500000.0, 1500000.0, 24, 1, "RESTRIC_LIST", 580),
            # Caso 3: Sin Habeas Data (Cat E - Rechazado) - Ana Gómez. Sin autorización de consulta, Datacrédito 710.
            ("888888", "Ana Gómez (Sin Habeas Data)", 8000000.0, 5000000.0, 2000000.0, 48, 0, "APROBADO", 710),
            # Caso 4: Requiere Codeudor (Cat C) - María Torres. Aportes bajos en proporción, ingresos y egresos ajustados, Datacrédito 620.
            ("505050", "María Torres (Perfil Ajustado)", 1500000.0, 3200000.0, 2100000.0, 14, 1, "APROBADO", 620),
            # Caso 5: Rechazado por Capacidad de Pago - Pedro Infante. Egresos superan ingresos libres, Datacrédito 450.
            ("404040", "Pedro Infante (Insolvencia SARC)", 500000.0, 1800000.0, 1750000.0, 8, 1, "APROBADO", 450),
            # Caso 6: Excelente Antigüedad pero Aportes Medios - Diana Castro, Datacrédito 780.
            ("202020", "Diana Castro (Antigüedad 10 años)", 4500000.0, 8000000.0, 3500000.0, 120, 1, "APROBADO", 780)
        ]
        
        cursor.executemany("""
        INSERT INTO asociados (cedula, nombre, aportes_sociales, ingresos, egresos, antiguedad_meses, autorizacion_habeas_data, estado_sarlaft, score_datacredito)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, seed_data)

        # Sembrar algunas solicitudes y scores históricos
        historical_requests = [
            (1, "101010", 25000000.0, 36, "consumo"),
            (2, "505050", 10000000.0, 48, "consumo"),
            (3, "404040", 5000000.0, 12, "creacion_propia")
        ]
        cursor.executemany("""
        INSERT INTO solicitudes_credito (id, asociado_id, monto_solicitado, plazo_meses, tipo_credito)
        VALUES (?, ?, ?, ?, ?);
        """, historical_requests)

        historical_scores = [
            (1, 910, 3.10, "A", "Aprobado"),
            (2, 530, 1.25, "C", "Requiere Codeudor"),
            (3, 150, 0.28, "E", "Rechazado")
        ]
        cursor.executemany("""
        INSERT INTO scoring_resultados (solicitud_id, puntaje_score, capacidad_pago, nivel_riesgo, estado_aprobacion)
        VALUES (?, ?, ?, ?, ?);
        """, historical_scores)

        conn.commit()
        print("Base de datos SQLite inicializada y sembrada correctamente.")

    conn.close()

def get_asociado(cedula: str) -> Optional[Dict]:
    """Obtiene la información de un asociado por su número de cédula de manera segura y parametrizada."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM asociados WHERE cedula = ?", (cedula,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None

def create_asociado(data: Dict) -> bool:
    """Inserta un nuevo asociado en la base de datos de manera parametrizada."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO asociados (cedula, nombre, aportes_sociales, ingresos, egresos, antiguedad_meses, autorizacion_habeas_data, estado_sarlaft, score_datacredito)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            data["cedula"],
            data["nombre"],
            data["aportes_sociales"],
            data["ingresos"],
            data["egresos"],
            data["antiguedad_meses"],
            1 if data["autorizacion_habeas_data"] else 0,
            data["estado_sarlaft"],
            data.get("score_datacredito", 600)
        ))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def upsert_asociado(data: Dict) -> bool:
    """Inserta o reemplaza un asociado en la base de datos (útil para importación desde Excel/CSV)."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT OR REPLACE INTO asociados (cedula, nombre, aportes_sociales, ingresos, egresos, antiguedad_meses, autorizacion_habeas_data, estado_sarlaft, score_datacredito)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            str(data["cedula"]),
            data["nombre"],
            float(data["aportes_sociales"]),
            float(data["ingresos"]),
            float(data["egresos"]),
            int(data["antiguedad_meses"]),
            1 if data["autorizacion_habeas_data"] else 0,
            data["estado_sarlaft"],
            int(data.get("score_datacredito", 600))
        ))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error al insertar/reemplazar asociado: {e}")
        return False
    finally:
        conn.close()


def create_solicitud(asociado_id: str, monto: float, plazo: int, tipo: str) -> Optional[int]:
    """Registra una nueva solicitud de crédito y retorna su ID asignado."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
        INSERT INTO solicitudes_credito (asociado_id, monto_solicitado, plazo_meses, tipo_credito)
        VALUES (?, ?, ?, ?);
        """, (asociado_id, monto, plazo, tipo))
        conn.commit()
        solicitud_id = cursor.lastrowid
        return solicitud_id
    except sqlite3.Error as e:
        print(f"Error al crear solicitud: {e}")
        return None
    finally:
        conn.close()

def save_scoring_resultado(solicitud_id: int, score: int, cp: float, riesgo: str, estado: str) -> bool:
    """Guarda los resultados del análisis de scoring de forma segura."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # Reemplaza o inserta por si se recalcula
        cursor.execute("""
        INSERT OR REPLACE INTO scoring_resultados (solicitud_id, puntaje_score, capacidad_pago, nivel_riesgo, estado_aprobacion, fecha_calculo)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """, (solicitud_id, score, cp, riesgo, estado))
        conn.commit()
        return True
    except sqlite3.Error as e:
        print(f"Error al guardar scoring: {e}")
        return False
    finally:
        conn.close()

def get_historial_creditos(cedula: str) -> List[Dict]:
    """Trae el historial completo de solicitudes y sus últimos scores para un asociado."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT s.id, s.monto_solicitado, s.plazo_meses, s.tipo_credito, s.fecha_solicitud,
           r.puntaje_score, r.capacidad_pago, r.nivel_riesgo, r.estado_aprobacion, r.fecha_calculo
    FROM solicitudes_credito s
    LEFT JOIN scoring_resultados r ON s.id = r.solicitud_id
    WHERE s.asociado_id = ?
    ORDER BY s.fecha_solicitud DESC;
    """, (cedula,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

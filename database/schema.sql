-- =====================================================================
-- SCRIPT DDL: BASE DE DATOS PARA SCORING Y GESTIÓN DE CARTERA (PostgreSQL)
-- Diseñado según estándares Supersolidaria (SARC, SARLAFT y Habeas Data)
-- =====================================================================

-- Tabla de Asociados (Deudores)
CREATE TABLE asociados (
    cedula VARCHAR(20) PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    aportes_sociales NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (aportes_sociales >= 0),
    ingresos NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (ingresos >= 0),
    egresos NUMERIC(15, 2) NOT NULL DEFAULT 0.00 CHECK (egresos >= 0),
    antiguedad_meses INT NOT NULL DEFAULT 0 CHECK (antiguedad_meses >= 0),
    autorizacion_habeas_data BOOLEAN DEFAULT FALSE NOT NULL,
    estado_sarlaft VARCHAR(30) DEFAULT 'APROBADO' NOT NULL CHECK (estado_sarlaft IN ('APROBADO', 'SOSPECHOSO', 'RESTRIC_LIST')),
    score_datacredito INT NOT NULL DEFAULT 600 CHECK (score_datacredito BETWEEN 150 AND 950),
    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Solicitudes de Crédito
CREATE TABLE solicitudes_credito (
    id SERIAL PRIMARY KEY,
    asociado_id VARCHAR(20) NOT NULL,
    monto_solicitado NUMERIC(15, 2) NOT NULL CHECK (monto_solicitado > 0),
    plazo_meses INT NOT NULL CHECK (plazo_meses > 0),
    tipo_credito VARCHAR(20) NOT NULL CHECK (tipo_credito IN ('consumo', 'vivienda', 'microcredito', 'creacion_propia')),
    fecha_solicitud TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_solicitudes_asociado FOREIGN KEY (asociado_id) REFERENCES asociados(cedula) ON DELETE CASCADE
);

-- Tabla de Resultados del Scoring Financiero (SARC)
CREATE TABLE scoring_resultados (
    id SERIAL PRIMARY KEY,
    solicitud_id INT NOT NULL UNIQUE,
    puntaje_score INT NOT NULL CHECK (puntaje_score BETWEEN 0 AND 1000),
    capacidad_pago NUMERIC(10, 2) NOT NULL CHECK (capacidad_pago >= 0),
    nivel_riesgo CHAR(1) NOT NULL CHECK (nivel_riesgo IN ('A', 'B', 'C', 'D', 'E')),
    estado_aprobacion VARCHAR(30) NOT NULL CHECK (estado_aprobacion IN ('Aprobado', 'Requiere Codeudor', 'Rechazado')),
    fecha_calculo TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_scoring_solicitud FOREIGN KEY (solicitud_id) REFERENCES solicitudes_credito(id) ON DELETE CASCADE
);

-- Índices optimizadores para consultas rápidas del Encargado de Cartera
CREATE INDEX idx_asociados_cedula ON asociados(cedula);
CREATE INDEX idx_solicitudes_asociado ON solicitudes_credito(asociado_id);
CREATE INDEX idx_scoring_solicitud ON scoring_resultados(solicitud_id);

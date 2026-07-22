// =====================================================================
// FRONTEND LOGIC FOR SARC COOP DASHBOARD
// Handles API fetching, UI state changes, formatting, and animations
// =====================================================================

document.addEventListener("DOMContentLoaded", () => {
    // Escuchar Enter en buscador
    document.getElementById("search-cedula").addEventListener("keypress", (e) => {
        if (e.key === "Enter") {
            buscarAsociado();
        }
    });

    document.getElementById("btn-buscar").addEventListener("click", buscarAsociado);

    // Inicializar el anillo del Score SVG
    inicializarCirculoScore();
});

// Cache local del asociado actual para simular solicitudes
let asociadoActual = null;

// Inicializa las propiedades de la barra circular de progreso SVG
let circumference = 439.8; // default 2 * PI * 70
function inicializarCirculoScore() {
    const circle = document.getElementById("score-ring");
    if (circle) {
        const radius = circle.r.baseVal.value;
        circumference = 2 * Math.PI * radius;
        circle.style.strokeDasharray = `${circumference} ${circumference}`;
        circle.style.strokeDashoffset = circumference;
    }
}

function setScoreProgress(score) {
    const circle = document.getElementById("score-ring");
    if (!circle) return;
    
    // El score va de 0 a 1000, calculamos porcentaje
    const percentage = score / 1000;
    const offset = circumference - (percentage * circumference);
    circle.style.strokeDashoffset = offset;

    // Cambiar color del círculo según el score
    if (score >= 800) {
        circle.style.stroke = "var(--color-success)";
    } else if (score >= 500) {
        circle.style.stroke = "var(--color-warning)";
    } else {
        circle.style.stroke = "var(--color-danger)";
    }
}

// Formateador de moneda en pesos colombianos (COP)
const formatCOP = (num) => {
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(num);
};

// Cargar Cédula desde los botones Demo rápidos
function cargarCedula(cedula) {
    const input = document.getElementById("search-cedula");
    input.value = cedula;
    buscarAsociado();
}

// Abre/Cierra el modal de registro
function toggleModal(show) {
    const modal = document.getElementById("modal-asociado");
    if (show) {
        modal.classList.remove("hidden");
    } else {
        modal.classList.add("hidden");
        document.getElementById("new-asociado-form").reset();
    }
}

// Buscar asociado por Cédula
async function buscarAsociado() {
    const cedula = document.getElementById("search-cedula").value.trim();
    if (!cedula) {
        alert("Por favor ingrese un número de cédula válido.");
        return;
    }

    try {
        const response = await fetch(`/api/asociados/${cedula}`);
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Error al buscar asociado.");
        }

        const asociado = await response.json();
        asociadoActual = asociado;
        
        // Actualizar UI del Perfil del Asociado
        document.getElementById("lbl-cedula").innerText = asociado.cedula;
        document.getElementById("lbl-nombre").innerText = asociado.nombre;
        document.getElementById("lbl-antiguedad").innerText = asociado.antiguedad_meses;
        document.getElementById("lbl-avatar").innerText = asociado.nombre.charAt(0).toUpperCase();

        // Formatear montos financieros
        document.getElementById("lbl-aportes").innerText = formatCOP(asociado.aportes_sociales);
        document.getElementById("lbl-ingresos").innerText = formatCOP(asociado.ingresos);
        document.getElementById("lbl-egresos").innerText = formatCOP(asociado.egresos);
        
        const excedente = asociado.ingresos - asociado.egresos;
        const excedenteLbl = document.getElementById("lbl-excedente");
        excedenteLbl.innerText = formatCOP(excedente);
        if (excedente < 0) {
            excedenteLbl.style.color = "var(--color-danger)";
        } else {
            excedenteLbl.style.color = "var(--color-primary)";
        }

        // Configurar Alertas Regulatorias visuales
        // 1. Habeas Data
        const boxHabeas = document.getElementById("box-habeas");
        const lblHabeas = document.getElementById("lbl-habeas");
        boxHabeas.className = "reg-indicator-box"; // reset
        if (asociado.autorizacion_habeas_data) {
            boxHabeas.classList.add("state-success");
            lblHabeas.innerText = "Autorizado / Firmado";
        } else {
            boxHabeas.classList.add("state-danger");
            lblHabeas.innerText = "NO AUTORIZADO";
        }

        // 2. SARLAFT
        const boxSarlaft = document.getElementById("box-sarlaft");
        const lblSarlaft = document.getElementById("lbl-sarlaft");
        boxSarlaft.className = "reg-indicator-box"; // reset
        if (asociado.estado_sarlaft === "APROBADO") {
            boxSarlaft.classList.add("state-success");
            lblSarlaft.innerText = "APROBADO (Sin alertas)";
        } else if (asociado.estado_sarlaft === "SOSPECHOSO") {
            boxSarlaft.classList.add("state-warning");
            lblSarlaft.innerText = "REVISIÓN MANUAL";
        } else {
            boxSarlaft.classList.add("state-danger");
            lblSarlaft.innerText = "ALERTA (RESTRIC_LIST)";
        }

        // Resetear Formulario de simulación con valores por defecto acordes al perfil
        if (asociado.aportes_sociales > 0) {
            // Sugiere un monto de crédito de 2.5 veces los aportes para ser retador
            document.getElementById("monto").value = Math.min(asociado.aportes_sociales * 2.5, 30000000);
        } else {
            document.getElementById("monto").value = 5000000;
        }

        // Cargar historial
        await cargarHistorial(cedula);

        // Ocultar bienvenida, mostrar sección de resultados
        document.getElementById("welcome-section").classList.add("hidden");
        document.getElementById("result-section").classList.remove("hidden");

        // Autoejecutar una primera simulación preliminar automática para conveniencia del analista
        document.getElementById("btn-calcular").click();

    } catch (error) {
        alert(error.message);
    }
}

// Carga el historial de créditos y scores
async function cargarHistorial(cedula) {
    try {
        const response = await fetch(`/api/asociados/${cedula}/historial`);
        if (!response.ok) throw new Error("No se pudo cargar el historial.");
        
        const historial = await response.json();
        const tbody = document.getElementById("historial-body");
        tbody.innerHTML = "";

        if (historial.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No hay solicitudes radicadas para este asociado.</td></tr>`;
            return;
        }

        historial.forEach(item => {
            const fecha = new Date(item.fecha_solicitud).toLocaleDateString('es-CO');
            const monto = formatCOP(item.monto_solicitado);
            const score = item.puntaje_score !== null ? item.puntaje_score : "-";
            const riesgo = item.nivel_riesgo !== null ? item.nivel_riesgo : "-";
            
            let badgeClass = "table-badge-rechazado";
            if (item.estado_aprobacion === "Aprobado") badgeClass = "table-badge-aprobado";
            if (item.estado_aprobacion === "Requiere Codeudor") badgeClass = "table-badge-codeudor";

            tbody.innerHTML += `
                <tr>
                    <td>${fecha}</td>
                    <td class="text-capitalize">${item.tipo_credito}</td>
                    <td>${monto}</td>
                    <td>${item.plazo_meses} meses</td>
                    <td class="font-bold">${score}</td>
                    <td><span class="table-risk risk-${riesgo}">${riesgo}</span></td>
                    <td><span class="table-badge ${badgeClass}">${item.estado_aprobacion}</span></td>
                </tr>
            `;
        });

    } catch (error) {
        console.error("Error al cargar historial:", error);
    }
}

// Analizar nueva solicitud de crédito (invoca motor de scoring)
async function analizarCredito(event) {
    if (event) event.preventDefault();

    if (!asociadoActual) return;

    const monto = parseFloat(document.getElementById("monto").value);
    const plazo = parseInt(document.getElementById("plazo").value);
    const tipo = document.getElementById("tipo_credito").value;

    const btn = document.getElementById("btn-calcular");
    btn.disabled = true;
    btn.innerHTML = "<span>Analizando variables SARC...</span>";

    try {
        const response = await fetch("/api/solicitudes", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                cedula: asociadoActual.cedula,
                monto_solicitado: monto,
                plazo_meses: plazo,
                tipo_credito: tipo
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Error en la simulación.");
        }

        const data = await response.json();
        const res = data.analisis;

        // Comportamiento si está bloqueado por regulaciones
        const isBlocked = !asociadoActual.autorizacion_habeas_data || asociadoActual.estado_sarlaft !== "APROBADO";

        if (isBlocked) {
            document.getElementById("score-result-card").classList.add("hidden");
            document.getElementById("blocker-card").classList.remove("hidden");
            document.getElementById("lbl-blocker-desc").innerText = res.observaciones;
        } else {
            document.getElementById("blocker-card").classList.add("hidden");
            document.getElementById("score-result-card").classList.remove("hidden");

            // Configurar resúmenes de score
            document.getElementById("lbl-score-num").innerText = res.puntaje_score;
            setScoreProgress(res.puntaje_score);

            // Nivel de Riesgo
            const lblRiesgo = document.getElementById("lbl-risk-cat");
            const lblRiesgoDesc = document.getElementById("lbl-risk-cat-desc");
            lblRiesgo.innerText = res.nivel_riesgo;
            
            const riesgosDesc = {
                "A": "Riesgo Normal",
                "B": "Riesgo Aceptable",
                "C": "Riesgo Apreciable",
                "D": "Riesgo Significativo",
                "E": "Riesgo de Incobrabilidad"
            };
            lblRiesgoDesc.innerText = riesgosDesc[res.nivel_riesgo] || "-";

            // Decisión Ejecutiva
            const decBox = document.getElementById("box-decision");
            const decTitle = document.getElementById("lbl-decision-estado");
            const decDesc = document.getElementById("lbl-decision-desc");

            decBox.className = "decision-box"; // reset
            decTitle.innerText = res.estado_aprobacion;
            decDesc.innerText = res.observaciones;

            if (res.estado_aprobacion === "Aprobado") {
                decBox.classList.add("decision-aprobado");
            } else if (res.estado_aprobacion === "Requiere Codeudor") {
                decBox.classList.add("decision-codeudor");
            } else {
                decBox.classList.add("decision-rechazado");
            }

            // Desglose de Ponderadores
            // 1. Reciprocidad (Max 350)
            const ptsRec = res.subscores.reciprocidad;
            document.getElementById("lbl-score-reciprocidad").innerText = `${ptsRec} / 350 pts`;
            document.getElementById("bar-reciprocidad").style.width = `${(ptsRec / 350) * 100}%`;

            // 2. Capacidad de Pago (Max 450)
            const ptsCap = res.subscores.capacidad;
            document.getElementById("lbl-score-capacidad").innerText = `${ptsCap} / 450 pts`;
            document.getElementById("bar-capacidad").style.width = `${(ptsCap / 450) * 100}%`;
            document.getElementById("lbl-cuota-estimada").innerText = formatCOP(res.cuota_estimada);
            document.getElementById("lbl-rcp-ratio").innerText = `${res.capacidad_pago}x`;

            // Color del RCP según nivel de riesgo
            const rcpLbl = document.getElementById("lbl-rcp-ratio");
            if (res.capacidad_pago < 1.0) {
                rcpLbl.style.color = "var(--color-danger)";
            } else if (res.capacidad_pago < 1.2) {
                rcpLbl.style.color = "var(--color-warning)";
            } else {
                rcpLbl.style.color = "var(--color-success)";
            }

            // 3. Antigüedad (Max 200)
            const ptsAnt = res.subscores.antiguedad;
            document.getElementById("lbl-score-antiguedad").innerText = `${ptsAnt} / 200 pts`;
            document.getElementById("bar-antiguedad").style.width = `${(ptsAnt / 200) * 100}%`;
        }

        // Recargar el historial para ver la nueva solicitud radicada
        await cargarHistorial(asociadoActual.cedula);

    } catch (error) {
        alert(error.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = "<span>Simular Scoring Financiero</span>";
    }
}

// Envío del formulario para crear un nuevo asociado
async function guardarNuevoAsociado(event) {
    event.preventDefault();

    const cedula = document.getElementById("new-cedula").value.trim();
    const nombre = document.getElementById("new-nombre").value.trim();
    const aportes = parseFloat(document.getElementById("new-aportes").value);
    const antiguedad = parseInt(document.getElementById("new-antiguedad").value);
    const ingresos = parseFloat(document.getElementById("new-ingresos").value);
    const egresos = parseFloat(document.getElementById("new-egresos").value);
    const sarlaft = document.getElementById("new-sarlaft").value;
    const habeas = document.getElementById("new-habeas").checked;

    try {
        const response = await fetch("/api/asociados", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                cedula: cedula,
                nombre: nombre,
                aportes_sociales: aportes,
                ingresos: ingresos,
                egresos: egresos,
                antiguedad_meses: antiguedad,
                autorizacion_habeas_data: habeas,
                estado_sarlaft: sarlaft
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Error al crear el asociado.");
        }

        alert(`Asociado ${nombre} registrado con éxito.`);
        toggleModal(false);
        
        // Cargar inmediatamente el nuevo asociado creado
        document.getElementById("search-cedula").value = cedula;
        buscarAsociado();

    } catch (error) {
        alert(error.message);
    }
}

"""
COTIZADOR DE COSTOS PARAMÉTRICOS - CYSA Constructora Espacio y Forma
=====================================================================
Para correr localmente:
    pip install -r requirements.txt
    streamlit run app.py

Para publicar gratis (link público):
    1. Sube app.py + requirements.txt + cysa_logo.jpeg a un repo de GitHub
    2. Entra a https://share.streamlit.io
    3. Conecta tu cuenta de GitHub y selecciona el repo
    4. Click "Deploy"
"""

import streamlit as st
import pandas as pd
import plotly.express as px
from fpdf import FPDF
from datetime import datetime
import os

# =========================================================
# CONFIGURACIÓN DE PÁGINA Y ESTILO (colores del logo CYSA)
# =========================================================
NAVY = "#0B1F35"
BLUE = "#1487FA"
GRAY = "#6B7280"
LIGHT_BG = "#F5F7FA"

st.set_page_config(
    page_title="CYSA | Cotizador de Construcción",
    page_icon="🏗️",
    layout="centered"
)

st.markdown(f"""
<style>
    .stApp {{
        background-color: {LIGHT_BG};
    }}
    h1, h2, h3 {{
        color: {NAVY};
        font-family: 'Helvetica Neue', sans-serif;
        letter-spacing: 0.5px;
    }}
    .stButton>button {{
        background-color: {BLUE};
        color: white;
        border-radius: 8px;
        border: none;
        padding: 0.6em 1.5em;
        font-weight: 600;
    }}
    .stButton>button:hover {{
        background-color: {NAVY};
        color: white;
    }}
    div[data-testid="stMetricValue"] {{
        color: {NAVY};
    }}
    .cysa-card {{
        background-color: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #E5E7EB;
        margin-bottom: 1rem;
    }}
</style>
""", unsafe_allow_html=True)

# =========================================================
# BASE DE DATOS DE COSTOS UNITARIOS (MXN/m2)
# Ajusta estos valores con tu tabla de precios real de CYSA
# =========================================================
COSTOS_UNITARIOS = {
    "Vivienda":   {"economico": 7500,  "medio": 11500, "alto": 18000},
    "Oficinas":   {"economico": 9500,  "medio": 14500, "alto": 22000},
    "Comercial":  {"economico": 8500,  "medio": 13000, "alto": 20000},
    "Industrial": {"economico": 6500,  "medio": 9500,  "alto": 14000},
    "Escuela":    {"economico": 8000,  "medio": 12000, "alto": 17000},
    "Hospital":   {"economico": 16000, "medio": 24000, "alto": 35000},
}

PARTIDAS = {
    "Preliminares y trazo":          0.03,
    "Cimentación":                   0.10,
    "Estructura":                    0.20,
    "Albañilería":                   0.15,
    "Instalación eléctrica":         0.08,
    "Instalación hidrosanitaria":    0.08,
    "Acabados":                      0.22,
    "Herrería, cancelería y vidrio": 0.07,
    "Pintura":                       0.04,
    "Limpieza y entrega":            0.03,
}

# Factores de ubicación de referencia (ajusta a tu criterio)
UBICACIONES = {
    "Morelia, Michoacán":        1.00,
    "Pátzcuaro, Michoacán":      0.97,
    "CDMX / Zona Metropolitana": 1.15,
    "Guadalajara, Jalisco":      1.08,
    "Monterrey, Nuevo León":     1.10,
    "Otra ciudad de Michoacán":  0.95,
    "Otro estado":               1.00,
}

def factor_niveles(n):
    if n <= 1: return 1.00
    elif n <= 3: return 1.05
    elif n <= 6: return 1.10
    else: return 1.18

def calcular(tipo_obra, calidad, area_m2, niveles, factor_ubicacion,
             pct_indirectos=0.15, pct_utilidad=0.12, iva=0.16):
    cu_base = COSTOS_UNITARIOS[tipo_obra][calidad]
    cu_ajustado = cu_base * factor_ubicacion * factor_niveles(niveles)
    costo_directo = cu_ajustado * area_m2
    costo_indirecto = costo_directo * pct_indirectos
    subtotal = costo_directo + costo_indirecto
    utilidad = subtotal * pct_utilidad
    subtotal_con_utilidad = subtotal + utilidad
    monto_iva = subtotal_con_utilidad * iva
    total = subtotal_con_utilidad + monto_iva
    return {
        "cu_ajustado": cu_ajustado,
        "costo_directo": costo_directo,
        "costo_indirecto": costo_indirecto,
        "utilidad": utilidad,
        "iva": monto_iva,
        "total": total,
        "total_m2": total / area_m2,
    }

# =========================================================
# CONTROL DE FLUJO (WIZARD) CON session_state
# =========================================================
if "paso" not in st.session_state:
    st.session_state.paso = 0

def siguiente():
    st.session_state.paso += 1

def anterior():
    st.session_state.paso -= 1

def reiniciar():
    for key in ["paso", "tipo_obra", "area_m2", "niveles", "ubicacion", "calidad"]:
        if key in st.session_state:
            del st.session_state[key]

try:
    logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cysa_logo.jpeg")
    if not os.path.exists(logo_path):
        logo_path = None
except Exception:
    logo_path = None

# =========================================================
# PASO 0: BIENVENIDA
# =========================================================
if st.session_state.paso == 0:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if os.path.exists(logo_path):
            st.image(logo_path, use_container_width=True)

    st.markdown(f"<h1 style='text-align:center;'>Bienvenido</h1>", unsafe_allow_html=True)
    st.markdown(f"<h3 style='text-align:center; color:{BLUE};'>Cotiza tu proyecto de construcción</h3>", unsafe_allow_html=True)
    st.markdown(
        f"""<p style='text-align:center; color:{GRAY};'>
        En unos minutos obtén un costo paramétrico estimado de tu obra,
        con base en la tabla de precios de CYSA Constructora Espacio y Forma.
        </p>""",
        unsafe_allow_html=True
    )
    st.write("")
    c1, c2, c3 = st.columns([1, 1, 1])
    with c2:
        st.button("Comenzar cotización →", on_click=siguiente, use_container_width=True)

# =========================================================
# PASO 1: TIPO DE OBRA
# =========================================================
elif st.session_state.paso == 1:
    st.progress(1/4)
    st.subheader("1. ¿Qué tipo de construcción quieres cotizar?")
    tipo_obra = st.radio(
        "Selecciona una opción:",
        options=list(COSTOS_UNITARIOS.keys()),
        index=list(COSTOS_UNITARIOS.keys()).index(st.session_state.get("tipo_obra", "Vivienda")),
        label_visibility="collapsed"
    )
    st.session_state.tipo_obra = tipo_obra

    st.write("")
    c1, c2 = st.columns(2)
    c1.button("← Atrás", on_click=anterior, use_container_width=True)
    c2.button("Siguiente →", on_click=siguiente, use_container_width=True)

# =========================================================
# PASO 2: DATOS DEL PROYECTO (m2, niveles, ubicación)
# =========================================================
elif st.session_state.paso == 2:
    st.progress(2/4)
    st.subheader("2. Datos de tu proyecto")

    area_m2 = st.number_input(
        "Área a construir (m²)",
        min_value=1.0,
        value=st.session_state.get("area_m2", 100.0),
        step=5.0
    )
    niveles = st.number_input(
        "Número de niveles",
        min_value=1,
        value=st.session_state.get("niveles", 1),
        step=1
    )
    ubicacion = st.selectbox(
        "Ubicación del proyecto",
        options=list(UBICACIONES.keys()),
        index=list(UBICACIONES.keys()).index(st.session_state.get("ubicacion", "Morelia, Michoacán"))
    )

    st.session_state.area_m2 = area_m2
    st.session_state.niveles = niveles
    st.session_state.ubicacion = ubicacion

    st.write("")
    c1, c2 = st.columns(2)
    c1.button("← Atrás", on_click=anterior, use_container_width=True)
    c2.button("Siguiente →", on_click=siguiente, use_container_width=True)

# =========================================================
# PASO 3: NIVEL DE ACABADOS / CALIDAD
# =========================================================
elif st.session_state.paso == 3:
    st.progress(3/4)
    st.subheader("3. ¿En qué nivel quieres construir?")

    opciones = {
        "economico": "Económico — acabados básicos, funcionalidad esencial",
        "medio": "Medio — buena calidad, acabados intermedios",
        "alto": "Alto — acabados premium, diseño y materiales de mayor especificación",
    }
    calidad_actual = st.session_state.get("calidad", "medio")
    calidad_label = st.radio(
        "Selecciona un nivel:",
        options=list(opciones.values()),
        index=list(opciones.keys()).index(calidad_actual),
        label_visibility="collapsed"
    )
    calidad = [k for k, v in opciones.items() if v == calidad_label][0]
    st.session_state.calidad = calidad

    st.write("")
    c1, c2 = st.columns(2)
    c1.button("← Atrás", on_click=anterior, use_container_width=True)
    c2.button("Ver resultado →", on_click=siguiente, use_container_width=True)

# =========================================================
# PASO 4: RESULTADO
# =========================================================
elif st.session_state.paso == 4:
    tipo_obra = st.session_state.tipo_obra
    area_m2 = st.session_state.area_m2
    niveles = st.session_state.niveles
    ubicacion = st.session_state.ubicacion
    calidad = st.session_state.calidad
    factor_ubicacion = UBICACIONES[ubicacion]

    resultado = calcular(tipo_obra, calidad, area_m2, niveles, factor_ubicacion)

    st.progress(4/4)
    if os.path.exists(logo_path):
        st.image(logo_path, width=180)

    st.subheader("Tu cotización estimada")
    st.caption(f"{tipo_obra} | {area_m2:,.0f} m² | {niveles} nivel(es) | {ubicacion} | Nivel {calidad.capitalize()}")

    st.markdown(
        f"""<div class="cysa-card">
        <h2 style="text-align:center; color:{BLUE}; margin:0;">${resultado['total']:,.0f} MXN</h2>
        <p style="text-align:center; color:{GRAY}; margin:0;">Costo total estimado de construcción</p>
        </div>""",
        unsafe_allow_html=True
    )

    c1, c2 = st.columns(2)
    c1.metric("Costo por m²", f"${resultado['total_m2']:,.0f}")
    c2.metric("Costo directo de obra", f"${resultado['costo_directo']:,.0f}")

    with st.expander("Ver desglose completo"):
        df_desglose = pd.DataFrame([
            {"Concepto": "Costo directo", "Monto": resultado["costo_directo"]},
            {"Concepto": "Indirectos", "Monto": resultado["costo_indirecto"]},
            {"Concepto": "Utilidad", "Monto": resultado["utilidad"]},
            {"Concepto": "IVA", "Monto": resultado["iva"]},
        ])
        st.dataframe(
            df_desglose.style.format({"Monto": "${:,.2f}"}),
            use_container_width=True, hide_index=True
        )

        costo_directo_ref = resultado["cu_ajustado"] * area_m2
        df_partidas = pd.DataFrame([
            {"Partida": p, "Monto": round(costo_directo_ref * pct, 2)}
            for p, pct in PARTIDAS.items()
        ]).sort_values("Monto", ascending=False)

        fig = px.pie(df_partidas, names="Partida", values="Monto",
                     title="Distribución del costo directo por partida",
                     color_discrete_sequence=px.colors.sequential.Blues_r)
        st.plotly_chart(fig, use_container_width=True)

    # ---- Exportar PDF ----
    def generar_pdf():
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Cotización de Construcción - CYSA", ln=True, align="C")
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, f"Tipo de obra: {tipo_obra}", ln=True)
        pdf.cell(0, 8, f"Área: {area_m2:,.0f} m2 | Niveles: {niveles} | Ubicación: {ubicacion}", ln=True)
        pdf.cell(0, 8, f"Nivel de acabados: {calidad.capitalize()}", ln=True)
        pdf.cell(0, 8, f"Fecha: {datetime.now().strftime('%d/%m/%Y')}", ln=True)
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 10, f"Total estimado: ${resultado['total']:,.2f} MXN", ln=True)
        pdf.cell(0, 8, f"Costo por m2: ${resultado['total_m2']:,.2f}", ln=True)
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 8, "Desglose:", ln=True)
        pdf.set_font("Helvetica", "", 9)
        for _, row in df_desglose.iterrows():
            pdf.cell(0, 7, f"{row['Concepto']}: ${row['Monto']:,.2f}", ln=True)
        pdf.ln(3)
        pdf.set_font("Helvetica", "I", 8)
        pdf.multi_cell(0, 5, "Esta es una estimación paramétrica de referencia. El costo final puede variar según proyecto ejecutivo, especificaciones técnicas y condiciones del sitio.")
        return bytes(pdf.output(dest='S'))

    st.download_button(
        "📥 Descargar cotización en PDF",
        data=generar_pdf(),
        file_name=f"cotizacion_cysa_{tipo_obra.lower()}.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    st.write("")
    c1, c2 = st.columns(2)
    c1.button("← Modificar datos", on_click=anterior, use_container_width=True)
    c2.button("🔄 Nueva cotización", on_click=reiniciar, use_container_width=True)

    st.caption("Los valores son estimaciones paramétricas de referencia. Para un presupuesto ejecutivo, contáctanos.")

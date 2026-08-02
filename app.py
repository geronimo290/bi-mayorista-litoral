import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import os

# 1. Configuración de la página de Streamlit
st.set_page_config(
    page_title="Dashboard BI - Mayorista del Litoral",
    page_icon=":bar_chart:",
    layout='wide',
    initial_sidebar_state='expanded'
)

# --- 1. SISTEMA DE AUTENTICACIÓN NATIVO ---
if "logeado" not in st.session_state:
    st.session_state["logeado"] = False

def cerrar_sesion():
    st.session_state["logeado"] = False

if not st.session_state["logeado"]:
    st.title("🔒 Acceso al Dashboard")
    st.markdown("Por favor, ingresá tus credenciales para acceder al servicio de BI.")

    with st.form("login_form"):
        usuario = st.text_input("Usuario")
        clave = st.text_input("Contraseña", type="password")
        submit = st.form_submit_button("Ingresar")

        if submit:
            if usuario == st.secrets["credenciales"]["usuario"] and clave == st.secrets["credenciales"]["clave"]:
                st.session_state["logeado"] = True
                st.rerun()
            else:
                st.error("Usuario o contraseña incorrectos.")

    st.stop()

# --- ESTILOS CSS PERSONALIZADOS ---
st.markdown("""
<style>
    .dark-card {
        background-color: #1E2A4D;
        border-radius: 20px;
        padding: 20px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        color: #FFFFFF;
        text-align: center;
    }
    div[data-testid="stMetric"] {
        background-color: #1E2A4D;
        border-radius: 20px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
    }
    div[data-testid="stMetricValue"] {
        color: #33C9C4;
    }
    [data-testid="stSidebar"] div[role="radiogroup"] div[data-baseweb="radio"] div:first-child {
        display: none;
    }
    [data-testid="stSidebar"] div[role="radiogroup"] label {
        background-color: #1E2A4D;
        border-radius: 20px;
        padding: 10px 15px;
        margin-bottom: 8px;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
        background-color: #33C9C4 !important;
    }
    [data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
        color: #1A2340 !important;
        font-weight: bold;
    }
    /* Título del gráfico, afuera del componente Plotly */
    .chart-title {
        color: #FFFFFF;
        font-size: 18px;
        font-weight: 600;
        margin-bottom: 6px;
    }
    /* Cajita de insight/recomendación debajo de cada gráfico */
    .insight-box {
        background-color: #1E2A4D;
        border-left: 4px solid #33C9C4;
        border-radius: 10px;
        padding: 12px 16px;
        margin-top: 8px;
        margin-bottom: 20px;
        color: #E8E8E8;
        font-size: 14px;
        line-height: 1.5;
    }
    .insight-box b {
        color: #33C9C4;
    }
</style>
""", unsafe_allow_html=True)


def insight_box(texto):
    """Muestra una cajita de análisis/recomendación debajo de un gráfico."""
    st.markdown(f"<div class='insight-box'>💡 {texto}</div>", unsafe_allow_html=True)


# --- 2. CARGA DE DATOS ---
@st.cache_data
def load_data():
    ruta_archivo = os.getenv("DATA_PATH", "data/processed/mayorista_litoral.parquet")
    try:
        df = pd.read_parquet(ruta_archivo)
        if df.empty:
            st.error("🚨 La base de datos se cargó, pero no contiene registros.")
            st.stop()
        df['date'] = pd.to_datetime(df['date'])
        return df
    except FileNotFoundError:
        st.error(f"🚨 Error crítico: No se encontró la base de datos en la ruta '{ruta_archivo}'.")
        st.info("Por favor, verificá que el proceso ETL se haya ejecutado y generado el archivo Parquet.")
        st.stop()
    except Exception as e:
        st.error(f"🚨 Ocurrió un error inesperado al leer los datos: {e}")
        st.stop()

df_master = load_data()

# ==========================================
# BARRA LATERAL (única fuente de navegación)
# ==========================================
st.sidebar.markdown("<h2 style='text-align: center; color: #FFFFFF;'>🏢 Mayorista Litoral</h2>", unsafe_allow_html=True)
st.sidebar.markdown("---")

st.sidebar.subheader("Navegación")
panel_seleccionado = st.sidebar.radio(
    "Ir a:",
    ["Resumen Comercial", "Inteligencia de Negocios (KPIs)"],
    label_visibility="collapsed"
)

st.sidebar.markdown('---')
st.sidebar.subheader('Filtros Globales')

sucursales_disponibles = df_master['sucursal'].unique().tolist()
sucursales_seleccionadas = st.sidebar.multiselect(
    'Sucursales',
    options=sucursales_disponibles,
    default=sucursales_disponibles
)

st.sidebar.markdown("---")
st.sidebar.button("Cerrar sesión", on_click=cerrar_sesion)

# ==========================================
# ENCABEZADO Y SELECTOR DE PERÍODO
# ==========================================
col_titulo, col_selector = st.columns([3, 1])

with col_titulo:
    st.markdown(f"<h2 style='color: #FFFFFF; margin-bottom: 0;'>{panel_seleccionado}</h2>", unsafe_allow_html=True)

with col_selector:
    periodo = st.selectbox("Período", ["Último Mes", "Mes Anterior", "Último Año", "Todo el Histórico"], label_visibility="collapsed")

fecha_referencia = df_master['date'].max()

if periodo == "Último Mes":
    df_filtered = df_master[
        (df_master['date'].dt.year == fecha_referencia.year) &
        (df_master['date'].dt.month == fecha_referencia.month)
    ]
elif periodo == "Mes Anterior":
    mes_ant = fecha_referencia.month - 1 if fecha_referencia.month > 1 else 12
    anio_ant = fecha_referencia.year if fecha_referencia.month > 1 else fecha_referencia.year - 1
    df_filtered = df_master[
        (df_master['date'].dt.year == anio_ant) &
        (df_master['date'].dt.month == mes_ant)
    ]
elif periodo == "Último Año":
    df_filtered = df_master[df_master['date'].dt.year == fecha_referencia.year]
else:
    df_filtered = df_master.copy()

df_filtered = df_filtered[df_filtered['sucursal'].isin(sucursales_seleccionadas)]

if df_filtered.empty:
    st.warning("⚠️ No hay datos para el período y sucursales seleccionadas.")
    st.stop()

st.markdown("<br>", unsafe_allow_html=True)

# ==========================================
# RENDERIZADO DE PANELES
# ==========================================
if panel_seleccionado == "Resumen Comercial":

    ventas_totales = df_filtered['volumen_ventas'].sum()
    df_transacciones = df_filtered[['date', 'sucursal', 'transactions']].drop_duplicates()
    transacciones_totales = df_transacciones['transactions'].sum()
    ticket_promedio = ventas_totales / transacciones_totales if transacciones_totales > 0 else 0
    sucursal_lider = df_filtered.groupby('sucursal')['volumen_ventas'].sum().idxmax()
    categoria_lider = df_filtered.groupby('categoria')['volumen_ventas'].sum().idxmax()

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Volumen de Ventas", f"${ventas_totales:,.0f}")
    with col2:
        st.metric("Total Transacciones", f"{transacciones_totales:,.0f}")
    with col3:
        st.metric("Ticket Promedio", f"${ticket_promedio:,.2f}")

    st.markdown("<br>", unsafe_allow_html=True)

    col_chart1, col_chart2 = st.columns(2)
    with col_chart1:
        st.markdown("<div class='chart-title'>Evolución Temporal de Ventas</div>", unsafe_allow_html=True)
        df_temporal = df_filtered.groupby(pd.Grouper(key='date', freq='W'))['volumen_ventas'].sum().reset_index()
        fig_line = px.line(df_temporal, x='date', y='volumen_ventas',
                           color_discrete_sequence=['#33C9C4'])
        fig_line.update_layout(
            paper_bgcolor='#1E2A4D', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#FFFFFF'), margin=dict(l=20, r=20, t=20, b=20)
        )
        st.plotly_chart(fig_line, use_container_width=True)
        insight_box(
            f"El volumen semanal de ventas está liderado por <b>{sucursal_lider}</b>. "
            f"Usá este gráfico para detectar semanas atípicas antes de que se conviertan en tendencia."
        )

    with col_chart2:
        st.markdown("<div class='chart-title'>Desempeño por Sucursal</div>", unsafe_allow_html=True)
        df_sucursales = df_filtered.groupby('sucursal')['volumen_ventas'].sum().reset_index().sort_values('volumen_ventas', ascending=True)
        fig_bar_h = px.bar(df_sucursales, x='volumen_ventas', y='sucursal', orientation='h',
                           color_discrete_sequence=['#4A6CD4'])
        fig_bar_h.update_layout(
            paper_bgcolor='#000000', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#1B2440'), margin=dict(l=20, r=20, t=20, b=20)
        )
        st.plotly_chart(fig_bar_h, use_container_width=True)
        sucursal_mas_baja = df_sucursales.iloc[0]['sucursal']
        insight_box(
            f"<b>{sucursal_mas_baja}</b> es la sucursal con menor volumen del período. "
            f"Si esto se repite mes a mes, conviene revisar stock o promociones locales ahí."
        )

    st.markdown("<div class='chart-title'>Top 5 Categorías más vendidas</div>", unsafe_allow_html=True)
    df_categorias = df_filtered.groupby('categoria')['volumen_ventas'].sum().reset_index().sort_values('volumen_ventas', ascending=False).head(5)
    fig_bar_v = px.bar(df_categorias, x='categoria', y='volumen_ventas',
                       color_discrete_sequence=['#33C9C4'])
    fig_bar_v.update_layout(
        paper_bgcolor='#000000', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='#1B2440'), margin=dict(l=20, r=20, t=20, b=20)
    )
    st.plotly_chart(fig_bar_v, use_container_width=True)
    insight_box(
        f"<b>{categoria_lider}</b> es la categoría que más tracciona en el período. "
        f"Priorizá que nunca falte stock de esta categoría en las sucursales top."
    )

elif panel_seleccionado == "Inteligencia de Negocios (KPIs)":

    df_promo = df_filtered.copy()
    df_promo['tiene_promo'] = df_promo['productos_en_promo'] > 0
    promo_cat = df_promo.groupby(['categoria', 'tiene_promo'])['volumen_ventas'].mean().unstack()
    if True in promo_cat.columns and False in promo_cat.columns:
        promo_cat = promo_cat.dropna(subset=[True, False])
        promo_cat['lift'] = ((promo_cat[True] - promo_cat[False]) / promo_cat[False]) * 100
        promo_lift = promo_cat['lift'].mean()
    else:
        promo_lift = 0.0

    df_diario_holidays = df_filtered.groupby(['date', 'is_holiday'])['volumen_ventas'].sum().reset_index()
    ventas_feriado = df_diario_holidays[df_diario_holidays['is_holiday'] == True]['volumen_ventas'].mean()
    ventas_normal = df_diario_holidays[df_diario_holidays['is_holiday'] == False]['volumen_ventas'].mean()
    if pd.notna(ventas_normal) and ventas_normal > 0 and pd.notna(ventas_feriado):
        holiday_lift = ((ventas_feriado - ventas_normal) / ventas_normal) * 100
    else:
        holiday_lift = 0.0

    df_alertas = df_filtered.copy()
    df_alertas['media_cat'] = df_alertas.groupby(['sucursal', 'categoria'])['volumen_ventas'].transform('mean')
    df_alertas['std_cat'] = df_alertas.groupby(['sucursal', 'categoria'])['volumen_ventas'].transform('std')
    df_alertas['z_score'] = np.where(df_alertas['std_cat'] > 0, (df_alertas['volumen_ventas'] - df_alertas['media_cat']) / df_alertas['std_cat'], 0)
    quiebres = df_alertas[(df_alertas['z_score'] < -2) & (df_alertas['volumen_ventas'] == 0)]
    quiebres_agrupados = quiebres.groupby(['sucursal', 'categoria']).size().reset_index(name='dias_quiebre').sort_values('dias_quiebre', ascending=False)

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Efectividad de Promociones (Lift)", f"{promo_lift:.1f}%")
    with col2:
        st.metric("Impacto de Feriados", f"{holiday_lift:.1f}%")

    st.markdown("<br>", unsafe_allow_html=True)

    col_chart1, col_chart2 = st.columns(2)
    with col_chart1:
        st.markdown("<div class='chart-title'>Análisis de Promociones</div>", unsafe_allow_html=True)
        top_cats = df_filtered.groupby('categoria')['volumen_ventas'].sum().nlargest(5).index
        df_promo_chart = df_filtered[df_filtered['categoria'].isin(top_cats)].copy()
        df_promo_chart['estado_promo'] = np.where(df_promo_chart['productos_en_promo'] > 0, 'Con Promoción', 'Sin Promoción')
        promo_agrupado = df_promo_chart.groupby(['categoria', 'estado_promo'])['volumen_ventas'].mean().reset_index()
        fig_promo = px.bar(promo_agrupado, x='categoria', y='volumen_ventas', color='estado_promo', barmode='group',
                           color_discrete_map={'Con Promoción': '#33C9C4', 'Sin Promoción': '#2A3350'})
        fig_promo.update_layout(
            paper_bgcolor='#000000', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#1B2440'), margin=dict(l=20, r=20, t=20, b=20),
            legend=dict(font=dict(color='#FFFFFF'), bgcolor='rgba(0,0,0,0)', title_text='')
        )
        st.plotly_chart(fig_promo, use_container_width=True)
        insight_box(
            f"Las promociones activas mueven la demanda en promedio un <b>{promo_lift:.1f}%</b>. "
            f"Validá si ese volumen extra compensa el descuento aplicado al margen antes de repetir la promo."
        )

    with col_chart2:
        st.markdown("<div class='chart-title'>Efecto Calendario</div>", unsafe_allow_html=True)
        df_diario_holidays['Tipo de Día'] = np.where(df_diario_holidays['is_holiday'], 'Feriado', 'Normal')
        fig_box = px.box(df_diario_holidays, x='Tipo de Día', y='volumen_ventas', color='Tipo de Día',
                         color_discrete_map={'Feriado': '#33C9C4', 'Normal': '#4A6CD4'})
        fig_box.update_layout(
            paper_bgcolor='#1E2A4D', plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#FFFFFF'), margin=dict(l=20, r=20, t=20, b=20),
            showlegend=False
        )
        st.plotly_chart(fig_box, use_container_width=True)
        insight_box(
            f"El impacto de los feriados sobre la demanda es del <b>{holiday_lift:.1f}%</b>. "
            f"Ajustá la logística de reposición 48hs antes de cada feriado para no quedarte corto de stock."
        )

    st.markdown("---")
    st.markdown("<div class='chart-title'>⚠️ Alertas de Posible Quiebre de Stock</div>", unsafe_allow_html=True)
    if quiebres_agrupados.empty:
        st.info("No se detectaron caídas anómalas severas en el período seleccionado.")
    else:
        st.dataframe(
            quiebres_agrupados.rename(columns={
                'sucursal': 'Sucursal',
                'categoria': 'Categoría Afectada',
                'dias_quiebre': 'Días Críticos (Venta = 0)'
            }),
            use_container_width=True,
            hide_index=True
        )
        insight_box(
            "Revisá de forma urgente el inventario de las categorías listadas arriba para no perder ventas por falta de stock."
        )
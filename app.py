import streamlit as st
import pandas as pd 
import numpy as np
import plotly.express as px
import os

# 1. Condiguracion de la pagina de Streamlit

st.set_page_config(
    page_title="Dashboard BI - Mayorista del Litoral",
    page_icon=":bar_chart:",
    layout='wide',
    initial_sidebar_state='expanded'
)

# --- 1. SISTEMA DE AUTENTICACIÓN NATIVO ---
# Inicializamos la variable de sesión si no existe
if "logeado" not in st.session_state:
    st.session_state["logeado"] = False

# Función para cerrar sesión
def cerrar_sesion():
    st.session_state["logeado"] = False

# Si no está logeado, mostramos el formulario y frenamos el resto
if not st.session_state["logeado"]:
    st.title("🔒 Acceso al Dashboard")
    st.markdown("Por favor, ingresá tus credenciales para acceder al servicio de BI.")
    
    with st.form("login_form"):
        usuario = st.text_input("Usuario")
        clave = st.text_input("Contraseña", type="password")
        submit = st.form_submit_button("Ingresar")
        
        if submit:
            # Comparamos con las credenciales limpias en secrets.toml
            if usuario == st.secrets["credenciales"]["usuario"] and clave == st.secrets["credenciales"]["clave"]:
                st.session_state["logeado"] = True
                st.rerun() # Recarga la página y pasa de largo este bloque
            else:
                st.error("Usuario o contraseña incorrectos.")
                
    st.stop() # Frena la ejecución del código acá abajo si no hay login exitoso

# --- 2. EL DASHBOARD (Solo llega acá si el login fue exitoso) ---
st.sidebar.title("🏢 Bienvenido, Mayorista Litoral")

#------------------------------------------------------------------#

# 2. Carga de datos con parquet
@st.cache_data  # hace que el parquet se lea de disco una sola vez
def load_data():
    # Buscamos la variable de entorno. Si no existe (ej. corriendo local), usa la ruta por defecto.
    ruta_archivo = os.getenv("DATA_PATH", "data/processed/mayorista_litoral.parquet")
    
    try:
        df = pd.read_parquet(ruta_archivo)
        
        # Validación extra: ¿El dataframe está vacío?
        if df.empty:
            st.error("🚨 La base de datos se cargó, pero no contiene registros.")
            st.stop()
            
        return df
        
    except FileNotFoundError:
        # Fallo elegante si el archivo no está
        st.error(f"🚨 Error crítico: No se encontró la base de datos en la ruta '{ruta_archivo}'.")
        st.info("Por favor, verificá que el proceso ETL se haya ejecutado y generado el archivo Parquet.")
        st.stop() # st.stop() frena la app acá mismo, evitando que los gráficos intenten renderizarse
        
    except Exception as e:
        # Cualquier otro error raro (archivo corrupto, falta de memoria, etc)
        st.error(f"🚨 Ocurrió un error inesperado al leer los datos: {e}")
        st.stop()

# Llamamos a la función
df_master = load_data()

# 3. Menu lateral (sidebar)
st.sidebar.title("Mayorista del Litoral")
st.sidebar.markdown("---")

#Navegacion entre panles 
panel_seleccionado = st.sidebar.radio(
    'Navegacion',
    ['Resumen Comercial', 'Inteligencia de Negocios (KPIs)']
)

st.sidebar.markdown('---')
st.sidebar.subheader('Filtros Globales')

#Filtros de fechas
fecha_min = df_master['date'].min()
fecha_max = df_master['date'].max()

fechas = st.sidebar.date_input('Seleccionar rango de fechas',
                               value=(fecha_min, fecha_max),
                               min_value=fecha_min,
                               max_value=fecha_max
)

#Filtros de sucursales 
sucursales_disponibles = df_master['sucursal'].unique().tolist()
sucursales_seleccionadas = st.sidebar.multiselect(
    'Sucursales',
    options=sucursales_disponibles,
    default=sucursales_disponibles                                  
)

st.sidebar.markdown("---")
st.sidebar.button("Cerrar sesión", on_click=cerrar_sesion)


# 4. Aplicar fitros al data frame

if len(fechas) == 2:
    start_date, end_date = fechas
    # Convertimos a datetime64[ns] para que Pandas filtre bien
    start_date = pd.to_datetime(start_date)
    end_date = pd.to_datetime(end_date)
    
    df_filtered = df_master[
        (df_master['date'] >= start_date) & 
        (df_master['date'] <= end_date) &
        (df_master['sucursal'].isin(sucursales_seleccionadas))
    ]
else:
    df_filtered = df_master.copy()

if df_filtered.empty:
    st.warning("⚠️ No hay datos disponibles para la combinación de filtros seleccionada.")
    st.info("Intentá ampliar el rango de fechas o seleccionar otras sucursales.")
    st.stop() # Evitamos que el código intente calcular KPIs vacíos y crashee
    
# ==========================================
# RENDERIZADO DEL PANEL 1: RESUMEN COMERCIAL
# ==========================================
if panel_seleccionado == "Resumen Comercial":
    
    st.title("📈 Resumen Comercial")
    
    if df_filtered.empty:
        st.warning("No hay datos para los filtros seleccionados.")
    else:
        # --- CÁLCULO DE KPIs ---
        # Ventas totales
        ventas_totales = df_filtered['volumen_ventas'].sum()
        
        # Transacciones totales (Ojo acá: como las filas están por categoría, 
        # hay que agrupar por fecha y tienda para no duplicar tickets)
        df_transacciones = df_filtered[['date', 'sucursal', 'transactions']].drop_duplicates()
        transacciones_totales = df_transacciones['transactions'].sum()
        
        # Ticket promedio
        ticket_promedio = ventas_totales / transacciones_totales if transacciones_totales > 0 else 0
        
        # Para el resumen dinámico: buscar sucursal líder y categoría líder
        sucursal_lider = df_filtered.groupby('sucursal')['volumen_ventas'].sum().idxmax()
        categoria_lider = df_filtered.groupby('categoria')['volumen_ventas'].sum().idxmax()
        
        # --- RESUMEN EJECUTIVO DINÁMICO ---
        st.markdown(f"""
        > **Resumen Ejecutivo:** En el período seleccionado, la empresa generó un volumen de ventas equivalente a **${ventas_totales:,.0f}** a través de **{transacciones_totales:,.0f}** transacciones. 
        > La sucursal con mejor rendimiento es **{sucursal_lider}** y la categoría que más tracciona es **{categoria_lider}**.
        """)
        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- TARJETAS DE KPIs ---
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Volumen de Ventas (Total)", f"${ventas_totales:,.0f}")
        with col2:
            st.metric("Total Transacciones (Tickets)", f"{transacciones_totales:,.0f}")
        with col3:
            st.metric("Ticket Promedio", f"${ticket_promedio:,.2f}")
            
        st.markdown("---")
        
        # --- GRÁFICOS ---
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.subheader("Evolución Temporal de Ventas")
            # Agrupamos por semana (W) para que el gráfico de líneas no tenga tanto "ruido" diario
            df_temporal = df_filtered.groupby(pd.Grouper(key='date', freq='W'))['volumen_ventas'].sum().reset_index()
            fig_line = px.line(df_temporal, x='date', y='volumen_ventas', 
                               labels={'date': 'Fecha', 'volumen_ventas': 'Ventas ($)'},
                               color_discrete_sequence=['#1f77b4'])
            fig_line.update_layout(margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig_line, use_container_width=True)
            
        with col_chart2:
            st.subheader("Desempeño por Sucursal")
            df_sucursales = df_filtered.groupby('sucursal')['volumen_ventas'].sum().reset_index().sort_values('volumen_ventas', ascending=True)
            fig_bar_h = px.bar(df_sucursales, x='volumen_ventas', y='sucursal', orientation='h',
                               labels={'volumen_ventas': 'Ventas ($)', 'sucursal': ''},
                               color='volumen_ventas', color_continuous_scale='Blues')
            fig_bar_h.update_layout(showlegend=False, margin=dict(l=0, r=0, t=30, b=0))
            st.plotly_chart(fig_bar_h, use_container_width=True)
            
        # Gráfico de ancho completo para la composición
        st.subheader("Top 5 Categorías más vendidas")
        df_categorias = df_filtered.groupby('categoria')['volumen_ventas'].sum().reset_index().sort_values('volumen_ventas', ascending=False).head(5)
        fig_bar_v = px.bar(df_categorias, x='categoria', y='volumen_ventas',
                           labels={'categoria': 'Categoría', 'volumen_ventas': 'Ventas ($)'},
                           color='volumen_ventas', color_continuous_scale='Teal')
        fig_bar_v.update_layout(showlegend=False)
        st.plotly_chart(fig_bar_v, use_container_width=True)

# ==========================================
# RENDERIZADO DEL PANEL 2: KPIS Y ANALÍTICA
# ==========================================
elif panel_seleccionado == "Inteligencia de Negocios (KPIs)":
    st.title("🧠 Inteligencia de Negocios (KPIs y Analítica)")
    
    if df_filtered.empty:
        st.warning("No hay datos para los filtros seleccionados.")
    else:
        # ==========================================
        # CÁLCULOS ESTADÍSTICOS Y KPIS
        # ==========================================
        
        # 1. Promo Lift % (Corregido por Categoría)
        df_promo = df_filtered.copy()
        df_promo['tiene_promo'] = df_promo['productos_en_promo'] > 0
        
        # Promedio de ventas agrupado por categoría y estado de promo
        promo_cat = df_promo.groupby(['categoria', 'tiene_promo'])['volumen_ventas'].mean().unstack()
        
        # Verificamos que existan columnas True (con promo) y False (sin promo)
        if True in promo_cat.columns and False in promo_cat.columns:
            # Filtramos categorías que tengan datos en ambos escenarios
            promo_cat = promo_cat.dropna(subset=[True, False])
            
            # Calculamos el lift porcentual por categoría
            promo_cat['lift'] = ((promo_cat[True] - promo_cat[False]) / promo_cat[False]) * 100
            
            # El Lift general es el promedio de los lifts categóricos
            promo_lift = promo_cat['lift'].mean()
        else:
            promo_lift = 0.0

        # 2. Holiday Lift %
        # Agrupamos por día primero para ver la venta total del día, luego promediamos feriados vs normales
        df_diario_holidays = df_filtered.groupby(['date', 'is_holiday'])['volumen_ventas'].sum().reset_index()
        ventas_feriado = df_diario_holidays[df_diario_holidays['is_holiday'] == True]['volumen_ventas'].mean()
        ventas_normal = df_diario_holidays[df_diario_holidays['is_holiday'] == False]['volumen_ventas'].mean()
        
        if pd.notna(ventas_normal) and ventas_normal > 0 and pd.notna(ventas_feriado):
            holiday_lift = ((ventas_feriado - ventas_normal) / ventas_normal) * 100
        else:
            holiday_lift = 0.0

        # 3. Z-Score (Alertas de Quiebre de Stock)
        # Calculamos media y desvío por sucursal y categoría sobre el rango filtrado
        df_alertas = df_filtered.copy()
        df_alertas['media_cat'] = df_alertas.groupby(['sucursal', 'categoria'])['volumen_ventas'].transform('mean')
        df_alertas['std_cat'] = df_alertas.groupby(['sucursal', 'categoria'])['volumen_ventas'].transform('std')
        
        # Fórmula Z-Score (evitando división por cero si std es 0 o NaN)
        df_alertas['z_score'] = np.where(
            df_alertas['std_cat'] > 0,
            (df_alertas['volumen_ventas'] - df_alertas['media_cat']) / df_alertas['std_cat'],
            0
        )
        
        # Filtro estricto: Z-Score < -2 Y ventas == 0 (Aca brilla el ajuste del ETL)
        quiebres = df_alertas[(df_alertas['z_score'] < -2) & (df_alertas['volumen_ventas'] == 0)]
        quiebres_agrupados = quiebres.groupby(['sucursal', 'categoria']).size().reset_index(name='dias_quiebre')
        quiebres_agrupados = quiebres_agrupados.sort_values('dias_quiebre', ascending=False)

        # ==========================================
        # RENDERIZADO DE INTERFAZ
        # ==========================================
        
        # --- CONCLUSIÓN DINÁMICA DESTACADA ---
        impacto_promo_txt = "aumentan" if promo_lift > 0 else "reducen"
        impacto_feriado_txt = "positivo" if holiday_lift > 0 else "negativo"
        
        st.success(f"""
        **💡 Insight Principal:** Las promociones activas {impacto_promo_txt} la demanda promedio en un **{promo_lift:.1f}%**. 
        El efecto de los feriados tiene un impacto **{impacto_feriado_txt}** del **{holiday_lift:.1f}%** sobre la media diaria. 
        Se detectaron **{len(quiebres_agrupados)}** alertas críticas de posible pérdida de stock.
        """)
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- TARJETAS DE KPIS ---
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Efectividad de Promociones (Promo Lift)", f"{promo_lift:.1f}%", 
                      delta="Atención: Rentabilidad no evaluada" if promo_lift > 0 else "Promo Ineficaz", 
                      delta_color="off")
        with col2:
            st.metric("Impacto de Feriados (Holiday Lift)", f"{holiday_lift:.1f}%", 
                      delta="Aumento de Demanda" if holiday_lift > 0 else "Caída de Demanda",
                      delta_color="normal" if holiday_lift > 0 else "inverse")
            
        st.markdown("---")
        
        # --- GRÁFICOS Y TABLAS ---
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.subheader("Análisis de Promociones (Top 5 Categorías)")
            # Preparamos data comparativa para las categorías que más venden
            top_cats = df_filtered.groupby('categoria')['volumen_ventas'].sum().nlargest(5).index
            df_promo_chart = df_filtered[df_filtered['categoria'].isin(top_cats)].copy()
            df_promo_chart['estado_promo'] = np.where(df_promo_chart['productos_en_promo'] > 0, 'Con Promoción', 'Sin Promoción')
            
            promo_agrupado = df_promo_chart.groupby(['categoria', 'estado_promo'])['volumen_ventas'].mean().reset_index()
            
            fig_promo = px.bar(promo_agrupado, x='categoria', y='volumen_ventas', color='estado_promo', barmode='group',
                               labels={'volumen_ventas': 'Venta Promedio', 'categoria': 'Categoría'},
                               color_discrete_sequence=['#ff7f0e', '#1f77b4'])
            fig_promo.update_layout(legend_title_text='Estado')
            st.plotly_chart(fig_promo, use_container_width=True)
            
        with col_chart2:
            st.subheader("Efecto Calendario: Feriados vs Normales")
            # Un boxplot es ideal para ver la dispersión y los outliers
            df_diario_holidays['Tipo de Día'] = np.where(df_diario_holidays['is_holiday'], 'Feriado', 'Normal')
            fig_box = px.box(df_diario_holidays, x='Tipo de Día', y='volumen_ventas', color='Tipo de Día',
                             labels={'volumen_ventas': 'Venta Total Diaria'},
                             color_discrete_sequence=['#d62728', '#2ca02c'])
            fig_box.update_layout(showlegend=False)
            st.plotly_chart(fig_box, use_container_width=True)
            
        st.markdown("---")
        
        # --- TABLA DE ALERTAS Y RECOMENDACIONES ---
        col_alertas, col_recom = st.columns([1.5, 1])
        
        with col_alertas:
            st.subheader("⚠️ Alertas de Posible Quiebre de Stock")
            st.caption("Caídas anómalas de ventas a 0, considerando el volumen histórico de la sucursal.")
            
            if quiebres_agrupados.empty:
                st.info("No se detectaron caídas anómalas severas (Z-Score < -2) en el período seleccionado.")
            else:
                # Renombramos para presentar prolijo
                st.dataframe(
                    quiebres_agrupados.rename(columns={
                        'sucursal': 'Sucursal', 
                        'categoria': 'Categoría Afectada', 
                        'dias_quiebre': 'Días Críticos (Venta = 0)'
                    }),
                    use_container_width=True,
                    hide_index=True
                )
                
        with col_recom:
            st.subheader("📌 Recomendaciones")
            st.markdown(f"""
            - **Gestión de Promociones:** Validar si el incremento del **{promo_lift:.1f}%** en volumen compensa el descuento aplicado sobre el margen de ganancia.
            - **Previsión de Calendario:** El impacto de los feriados es del **{holiday_lift:.1f}%**. Ajustar la logística de reposición 48 hs antes.
            - **Control de Inventario:** Revisar de forma urgente el inventario de las categorías listadas en la tabla de alertas para mitigar la pérdida de oportunidad.
            """)
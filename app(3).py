import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title=\"Dashboard Logístico - Incidencias\", layout=\"wide\")

@st.cache_data
def load_and_clean(file):
    df = pd.read_excel(file)
    text_cols = df.select_dtypes(include=['object']).columns
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip().str.upper()
    for col in df.columns:
        if 'fecha' in col.lower() or 'date' in col.lower():
            df[col] = pd.to_datetime(df[col], errors='coerce')
    df = df.fillna('UNKNOWN')
    return df

def process_kpis(df):
    sorting_err = ['ERROR DE CLASIFICACIÓN', 'ERROR ASIGNACIÓN RUTA', 'CP ERRÓNEO']
    capacity_err = ['MERCANCÍA NO CARGADA PROBLEMAS DE CAPACIDAD', 'SIN TIEMPO PARA EFECTUAR EL SERVICIO']
    df['is_sorting_error'] = df['Incidencia'].str.contains('|'.join(sorting_err), na=False, case=False)
    df['is_capacity_issue'] = df['Incidencia'].str.contains('|'.join(capacity_err), na=False, case=False)
    return df

st.sidebar.header("Configuración")
uploaded_file = st.sidebar.file_uploader("Cargar Excel de Incidencias", type=["xlsx"])

st.title("🚚 Análisis Operativo de Nave")

if uploaded_file:
    data = load_and_clean(uploaded_file)
    data = process_kpis(data)
    total = len(data)
    sort_errs = data['is_sorting_error'].sum()
    cap_errs = data['is_capacity_issue'].sum()
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Envíos", f"{total:,}")
    col2.metric("% Error Clasificación", f"{(sort_errs/total)*100:.2f}%", delta=f"{sort_errs} casos", delta_color="inverse")
    col3.metric("% Capacidad Excedida", f"{(cap_errs/total)*100:.2f}%", delta=f"{cap_errs} casos", delta_color="inverse")
    st.markdown("---")
    tab1, tab2, tab3 = st.tabs(["Análisis por Proveedor", "Geografía (CP)", "Rendimiento Repartidores"])
    with tab1:
        st.subheader("Incidencias por Proveedor")
        prov_df = data.groupby('Proveedor')[['is_sorting_error', 'is_capacity_issue']].sum().reset_index()
        prov_df['Total'] = prov_df['is_sorting_error'] + prov_df['is_capacity_issue']
        fig_prov = px.bar(prov_df.sort_values('Total', ascending=False).head(10), x='Proveedor', y=['is_sorting_error', 'is_capacity_issue'], title="Top 10 Proveedores Críticos", barmode='group')
        st.plotly_chart(fig_prov, use_container_width=True)
    with tab2:
        st.subheader("Puntos Calientes por Código Postal")
        cp_df = data.groupby('CP Destinatario')['is_capacity_issue'].mean().reset_index()
        cp_df['% Capacidad'] = cp_df['is_capacity_issue'] * 100
        fig_cp = px.bar(cp_df.sort_values('% Capacidad', ascending=False).head(15), x='CP Destinatario', y='% Capacidad', color='% Capacidad', color_continuous_scale='OrRd')
        st.plotly_chart(fig_cp, use_container_width=True)
    with tab3:
        st.subheader("Análisis de Riesgo: Volumen vs Errores")
        driver_df = data.groupby('Repartidor').agg(envios=('Num Envio', 'count'), err=('% Error Clasificación', lambda x: data.loc[x.index, 'is_sorting_error'].mean()*100)).reset_index()
        fig_driver = px.scatter(driver_df, x='envios', y='err', hover_name='Repartidor', size='envios', color='err', title="Dispersión de Errores por Repartidor")
        st.plotly_chart(fig_driver, use_container_width=True)
    with st.expander("Ver Tabla Dinámica Detallada"):
        st.dataframe(data[['Proveedor', 'Repartidor', 'CP Destinatario', 'Incidencia', 'is_sorting_error', 'is_capacity_issue']])
else:
    st.info("Por favor, carga un archivo Excel en la barra lateral para comenzar el análisis.")
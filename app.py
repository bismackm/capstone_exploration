import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Análisis de Frecuencia", layout="wide")
st.title("Inspección de Frecuencia de Muestreo")


@st.cache_data
def cargar_datos():
    df = pd.read_csv('Preliminar_Datos_Bruto.csv', sep=',')
    df['FECHA_MUESTREO'] = pd.to_datetime(df['FECHA_MUESTREO'])
    # Asegurar que ESTADO no tenga nulos para la agrupación
    df['ESTADO'] = df['ESTADO'].fillna('SIN ESTADO')
    return df


try:
    df = cargar_datos()

    min_date = df['FECHA_MUESTREO'].min().date()
    max_date = df['FECHA_MUESTREO'].max().date()
    # ---------------------------------------------------------
    # PÁNEL DE CONTROLES (Sidebar)
    # ---------------------------------------------------------
    st.sidebar.header("Controles de Visualización")

    # 1. Ajuste en el selector para incluir la opción de ver todos
    lista_componentes = ["TODOS (Comparativa)"] + list(df['LIMITES_COMPONENTE'].dropna().unique())
    componente_seleccionado = st.sidebar.selectbox(
        "Seleccionar Componente:",
        options=lista_componentes
    )

    # 2. Checkbox para alternar el desglose por estado
    desglosar_estado = False
    if componente_seleccionado != "TODOS (Comparativa)":
        desglosar_estado = st.sidebar.checkbox("Desglosar por Estado de Muestra", value=True)

    rango_fechas = st.sidebar.slider(
        "Rango de Fechas:",
        min_value=min_date,
        max_value=max_date,
        value=(min_date, max_date)
    )

    granularidad = st.sidebar.radio(
        "Agrupar por:",
        options=["Día", "Semana", "Mes"],
        horizontal=True
    )

    tipo_grafico = st.sidebar.radio(
        "Tipo de Gráfico:",
        options=["Área (Estilo Google)", "Barras", "Línea"],
        horizontal=True
    )

    # ---------------------------------------------------------
    # PROCESAMIENTO Y FILTRADO DE DATOS
    # ---------------------------------------------------------

    # Filtrado dinámico según la selección
    if componente_seleccionado == "TODOS (Comparativa)":
        mask = (df['FECHA_MUESTREO'].dt.date >= rango_fechas[0]) & (df['FECHA_MUESTREO'].dt.date <= rango_fechas[1])
    else:
        mask = (
                (df['LIMITES_COMPONENTE'] == componente_seleccionado) &
                (df['FECHA_MUESTREO'].dt.date >= rango_fechas[0]) &
                (df['FECHA_MUESTREO'].dt.date <= rango_fechas[1])
        )
    df_filtrado = df[mask].copy()

    if granularidad == "Día":
        freq = 'D'
    elif granularidad == "Semana":
        freq = 'W-MON'
    else:
        freq = 'ME'

    if not df_filtrado.empty:
        # Lógica de agrupación según los controles seleccionados
        if componente_seleccionado == "TODOS (Comparativa)":
            df_agrupado = (
                df_filtrado
                .groupby([pd.Grouper(key='FECHA_MUESTREO', freq=freq), 'LIMITES_COMPONENTE'])
                .size()
                .reset_index(name='Cantidad_Muestras')
            )
            color_col = 'LIMITES_COMPONENTE'
            titulo = f"Comparativa de Muestras de Todos los Componentes ({granularidad.lower()}s)"

        else:
            if desglosar_estado:
                df_agrupado = (
                    df_filtrado
                    .groupby([pd.Grouper(key='FECHA_MUESTREO', freq=freq), 'ESTADO'])
                    .size()
                    .reset_index(name='Cantidad_Muestras')
                )
                color_col = 'ESTADO'
            else:
                df_agrupado = (
                    df_filtrado
                    .groupby([pd.Grouper(key='FECHA_MUESTREO', freq=freq)])
                    .size()
                    .reset_index(name='Cantidad_Muestras')
                )
                color_col = None
            titulo = f"Distribución para: {componente_seleccionado} ({granularidad.lower()}s)"

        st.subheader(titulo)

        # Configuración base del gráfico
        graficos_config = {
            'x': 'FECHA_MUESTREO',
            'y': 'Cantidad_Muestras',
            'labels': {'FECHA_MUESTREO': 'Fecha', 'Cantidad_Muestras': 'N° de Muestras'},
            'template': "plotly_white"
        }

        if color_col:
            graficos_config['color'] = color_col

        # Renderizado del tipo de gráfico
        if tipo_grafico == "Área (Estilo Google)":
            fig = px.area(df_agrupado, **graficos_config)
        elif tipo_grafico == "Barras":
            fig = px.bar(df_agrupado, **graficos_config)
        else:
            fig = px.line(df_agrupado, markers=True, **graficos_config)

        if granularidad == "Mes":
            fig.update_xaxes(dtick="M1", tickformat="%b %Y")

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.warning("No hay datos para la selección actual o el rango de fechas.")

except FileNotFoundError:
    st.error("No se encontró el archivo. Por favor ajusta la ruta en pd.read_csv().")

# streamlit run app.py
import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
from io import StringIO

st.set_page_config(page_title="Bancos CR - Tipo de Cambio", page_icon="💰")

st.title("Calculadora de Tipo de Cambio CR 🇨🇷")
st.markdown("Datos reales de ventanilla de bancos comerciales.")

@st.cache_data(ttl=900)
def obtener_datos_ventanilla():
    url = "https://tipodecambio.info/ventanilla"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', {'id': 'miniTable'})
        
        if not table:
            return None
            
        html_str = str(table)
        df = pd.read_html(StringIO(html_str), decimal=',', thousands='.')[0]
        
        df = df.iloc[:, [0, 1, 2, 4]] 
        df.columns = ['Entidad', 'Compra', 'Venta', 'Fecha']
        
        df['Compra'] = df['Compra'].replace(r'[^\d,.]', '', regex=True).str.replace(',', '.').astype(float)
        df['Venta'] = df['Venta'].replace(r'[^\d,.]', '', regex=True).str.replace(',', '.').astype(float)
        
        return df.dropna()
    except Exception as e:
        st.error(f"Error técnico: {e}")
        return None

# --- LÓGICA DE LA APP ---
df = obtener_datos_ventanilla()

if df is not None:
    st.success("¡Tipos de cambio cargados con éxito!")
    
    bancos = sorted(df['Entidad'].unique().tolist())
    banco_sel = st.selectbox("Seleccione su Banco:", bancos)
    
    datos_banco = df[df['Entidad'] == banco_sel].iloc[0]
    compra = datos_banco['Compra']
    venta = datos_banco['Venta']
    
    c1, c2 = st.columns(2)
    c1.metric("El banco te COMPRA a:", f"₡{compra:,.2f}")
    c2.metric("El banco te VENDE a:", f"₡{venta:,.2f}")
    
    st.divider()
    
    # CALCULADORA AVANZADA
    st.subheader("Simulador de Conversión")
    
    opciones_conv = [
        "Tengo Colones ➔ ¿Cuánto recibo en Dólares?",
        "Tengo Dólares ➔ ¿Cuánto recibo en Colones?",
        "Ocupo X cantidad de Colones ➔ ¿Cuántos Dólares debo dar?",
        "Ocupo X cantidad de Dólares ➔ ¿Cuántos Colones debo dar?"
    ]
    
    modo = st.selectbox("¿Qué desea calcular?", opciones_conv)
    
    col_input, col_result = st.columns(2)
    
    with col_input:
        monto = st.number_input("Ingrese el monto:", min_value=0.0, value=1000.0, step=100.0)

    with col_result:
        # LOGICA DE LAS 4 COMBINACIONES
        if modo == "Tengo Colones ➔ ¿Cuánto recibo en Dólares?":
            # El banco me vende dólares, uso precio de Venta
            total = monto / venta
            st.metric("Recibirás:", f"${total:,.2f}")
            st.caption(f"Costo: ₡{monto:,.2f} / Venta: ₡{venta}")

        elif modo == "Tengo Dólares ➔ ¿Cuánto recibo en Colones?":
            # El banco me compra los dólares, uso precio de Compra
            total = monto * compra
            st.metric("Recibirás:", f"₡{total:,.2f}")
            st.caption(f"Cambio: ${monto:,.2f} * Compra: ₡{compra}")

        elif modo == "Ocupo X cantidad de Colones ➔ ¿Cuántos Dólares debo dar?":
            # Si ocupo colones, el banco me compra mis dólares a precio de Compra
            # Monto / Compra = Dólares que debo entregar
            total = monto / compra
            st.metric("Debes entregar:", f"${total:,.2f}")
            st.caption(f"Para obtener ₡{monto:,.2f} a precio compra: ₡{compra}")

        elif modo == "Ocupo X cantidad de Dólares ➔ ¿Cuántos Colones debo dar?":
            # Si ocupo dólares, el banco me los vende a precio de Venta
            # Monto * Venta = Colones que debo entregar
            total = monto * venta
            st.metric("Debes entregar:", f"₡{total:,.2f}")
            st.caption(f"Para obtener ${monto:,.2f} a precio venta: ₡{venta}")

    st.caption(f"Fecha de actualización: {datos_banco['Fecha']}")
    
    with st.expander("Ver tabla completa de todas las entidades"):
        st.dataframe(df.sort_values('Venta'), use_container_width=True)

else:
    st.error("No se pudieron procesar los datos.")
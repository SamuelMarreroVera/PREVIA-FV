import PySAM.Battwatts as bat
import pandas as pd
import numpy as np
from fvcore.datos import PVGIS_a_recurso_pysam, PVGIS_tmy
from fvcore.simulacion import (
    cargar_modelo_default as cargar_modelo_default_pysam,
    ejecutar_modelo,
)
from collections.abc import Mapping, Sequence
from typing import Any
import altair as alt
import streamlit as st

SERIES_BLUE = '#2a78d6'
SERIES_ORANGE = '#eb6834'
MUTED_GRAY = '#c3c2b7'
HEADER_BLUE = '#0d366b'

url_precios_energia = r"data\export_PrecioDeLaEnergiaExcedentariaDelAutoconsumoParaElMecanismoDeCompensacionSimplificada(PVPC)_2026-11-25_11_21.csv"
url_precios_excedentes = r"data\export_TerminoDeFacturacionDeEnergiaActivaDelPVPC20TDSumaComponentes_2026-11-25_11_26.csv"
url_demanda = r"data\export_DemandaEnGranCanaria_2026-11-25_16_33.csv"

nombre_modelo = "PVWattsBatteryResidential"

lat_long = [27.87, -15.43]  # Latitud y longitud de Agüimes, Gran Canaria
config_bateria = {
    "batt_simple_kw": 3,  # Potencia nominal de la batería en kW
    "batt_simple_kwh": 6  # Potencia nominal de la batería en kW
}

config_tarifas = {"en_electricity_rates": True, 
                  "ur_metering_option": 2.0,
                  #"rate_escalation":[0.5 for _ in range(25)],
                  "ur_en_ts_sell_rate":True,
                  "ur_en_ts_buy_rate":True
                  }

config_FV = { "azimuth": 0, 
             "module_type": 1, 
             "array_type": 1
             }

config_costes_instalacion = {"total_installed_cost": 20000,  # Coste total de la instalación en euros
                              }

config_costes_bateria = {"batt_replacement_option": 2 ,
                         "batt_replacement_schedule_percent": [5 for _ in range(25)],  # Reemplazo de la batería cada 5 años
                        "battery_per_kWh": 1000,  # Coste por kWh de la batería en euros
                              }

datos_sensibilidad = {
    "system_capacity": [3, 6, 9, 12, 15],  # Potencia nominal de la planta fotovoltaica en kW
    "tilt": [23, 28, 32],  # Inclinación del sistema fotovoltaico en grados
    "batt_simple_kwh": [0, 3, 6, 9]   # Potencia nominal de la batería en kWh
}



@st.cache_data
def cargar_datos(url):
    return pd.read_csv(url, sep=";", decimal=",")


@st.cache_data
def cargar_tmy_pvgis(lat_long):
    return PVGIS_tmy(lat_long)


@st.cache_data
def convertir_recurso_pysam(tmy, metadata):
    return PVGIS_a_recurso_pysam(tmy, metadata)


def configurar_modelo(
    modelo_instalacion,
    config_tarifas,
    config_bateria,
    config_FV,
    config_costes_instalacion,
    config_costes_bateria,
    recurso_pysam,
    demanda_kwh,
    precios_energia_kWh,
    precios_excedentes_kWh,
):
    modelo_instalacion['tarifas'].ElectricityRates.assign(config_tarifas)
    modelo_instalacion['tarifas'].Load.load_escalation = [2 for _ in range(25)]  # Escalado de la demanda del 2% anual
    modelo_instalacion["bateria"].Battery.assign( config_bateria)
    modelo_instalacion["planta"].SystemDesign.assign(config_FV)
    modelo_instalacion["financiacion"].SystemCosts.assign(config_costes_instalacion)  
    modelo_instalacion["financiacion"].BatterySystem.assign(config_costes_bateria)  

    # Neutralizar la tarifa por periodos de los defaults para no contar la energía dos veces
    modelo_instalacion['tarifas'].ElectricityRates.ur_ec_tou_mat = [[1, 1, 1e38, 0, 0.0, 0.0]]
    modelo_instalacion['tarifas'].ElectricityRates.ur_ec_sched_weekday = [[1] * 24 for _ in range(12)]
    modelo_instalacion['tarifas'].ElectricityRates.ur_ec_sched_weekend = [[1] * 24 for _ in range(12)]
    modelo_instalacion['tarifas'].ElectricityRates.ur_dc_enable = 0   # sin término de potencia (de momento)

    modelo_instalacion["planta"].SolarResource.solar_resource_data = recurso_pysam
    modelo_instalacion['tarifas'].Load.load = demanda_kwh
    modelo_instalacion["tarifas"].ElectricityRates.ur_ts_buy_rate = precios_energia_kWh
    modelo_instalacion["tarifas"].ElectricityRates.ur_ts_sell_rate = precios_excedentes_kWh
    return modelo_instalacion


@st.cache_data
def simulacion(
    nombre_modelo,
    datos_sensibilidad,
    config_tarifas,
    config_bateria,
    config_FV,
    config_costes_instalacion,
    config_costes_bateria,
    recurso_pysam,
    demanda_kwh,
    precios_energia_kWh,
    precios_excedentes_kWh,
):
    modelo_instalacion = cargar_modelo_default_pysam(nombre_modelo)
    configurar_modelo(
        modelo_instalacion,
        config_tarifas,
        config_bateria,
        config_FV,
        config_costes_instalacion,
        config_costes_bateria,
        recurso_pysam,
        demanda_kwh,
        precios_energia_kWh,
        precios_excedentes_kWh,
    )
    resultados_simulacion = {}

    print(" ### Iniciando simulación de sensibilidad ###")
    for kw in datos_sensibilidad["system_capacity"]:
        for grados in datos_sensibilidad["tilt"]:
            for kwh in datos_sensibilidad["batt_simple_kwh"]:
                print(f"## Simulando para: {kw} kW, {grados} grados, {kwh} kWh de batería ##")
                modelo_instalacion["planta"].SystemDesign.assign(
                    { "system_capacity": kw, "tilt": grados})
                modelo_instalacion["bateria"].Battery.assign({ "batt_simple_kwh": kwh})
                id = f"sensibilidad_PV_{kw}_tilt_{grados}_batt_{kwh}"
                resultados_simulacion[id] = ejecutar_modelo(modelo_instalacion)
                resultados_simulacion[id]["planta"].update({"system_capacity": kw, "tilt": grados})
                resultados_simulacion[id]["bateria"].update({"batt_simple_kwh": kwh})
    return resultados_simulacion


@st.cache_data
def resultados_economicos(resultados_simulacion,vars_planta,vars_financiacion,vars_bateria):
    filas = {}
    for key in resultados_simulacion.keys():
        fila = {
            var: resultados_simulacion[key]["planta"][var]
            for var in vars_planta
        }
        fila.update({
            var: resultados_simulacion[key]["financiacion"][var]
            for var in vars_financiacion
        })
        fila.update({
            var: resultados_simulacion[key]["bateria"][var]
            for var in vars_bateria
        })
        filas[key] = fila

    resultados_comparativa = pd.DataFrame.from_dict(filas, orient="index")
    datos_grafica = resultados_comparativa.rename_axis("caso").reset_index()
    return datos_grafica

@st.cache_resource
def grafica_comparativa_lcoe(datos_grafica, var_code,var_type):
    return alt.Chart(datos_grafica).mark_circle(size=60).encode(
    x="system_capacity:Q",
    y= var_code + ":"+ var_type,
    color="tilt:N",
    size="batt_simple_kwh:Q",
    tooltip=["tilt:Q", "batt_simple_kwh:Q", "system_capacity:Q", "capacity_factor:Q", "lcoe_nom:Q", "lcoe_real:Q", "npv:Q"],
    ).interactive()

def mapa_geoloc(geo_loc, titulo=None):
    return st.map(geo_loc, alt=titulo)

@st.cache_resource
def yearly_data_altair(
    result: Mapping[str, Any],
    titulo: str,
    componente_eje_principal: Sequence[str],
    vars_eje_principal: Sequence[str],
    etiqueta_eje_principal: str = "Valor",
    componente_eje_secundario: Sequence[str] | None = None,
    vars_eje_secundario: Sequence[str] | None = None,
    etiqueta_eje_secundario: str | None = None,
) -> alt.Chart | alt.LayerChart:
    """Crea un gráfico horario interactivo; devuelve un gráfico Altair."""
    datos_principales = pd.DataFrame(
        [
            {"hora": hora, "variable": variable, "valor": valor}
            for variable in vars_eje_principal
            for hora, valor in enumerate(result[componente_eje_principal][variable])
        ]
    )
    grafica_principal = alt.Chart(datos_principales).mark_line(opacity=0.6).encode(
        x=alt.X("hora:Q", title="Hora del año"),
        y=alt.Y("valor:Q", title=etiqueta_eje_principal),
        color=alt.Color("variable:N", title=None),
        tooltip=[
            alt.Tooltip("hora:Q", title="Hora del año"),
            alt.Tooltip("variable:N", title="Variable"),
            alt.Tooltip("valor:Q", title=etiqueta_eje_principal),
        ],
    )
    capas = [grafica_principal]

    if vars_eje_secundario:
        datos_secundarios = pd.DataFrame(
            [
                {"hora": hora, "variable": variable, "valor": valor}
                for variable in vars_eje_secundario
                for hora, valor in enumerate(result[componente_eje_secundario][variable])
            ]
        )
        etiqueta_secundaria = (
            etiqueta_eje_secundario or "Valor (eje secundario)"
        )
        grafica_secundaria = (
            alt.Chart(datos_secundarios)
            .mark_line(opacity=0.6)
            .encode(
                x=alt.X("hora:Q", title="Hora del año"),
                y=alt.Y(
                    "valor:Q",
                    title=etiqueta_secundaria,
                    axis=alt.Axis(orient="right"),
                ),
                color=alt.Color(
                    "variable:N",
                    scale=alt.Scale(
                        domain=list(vars_eje_secundario),
                        range=["orange"] * len(vars_eje_secundario),
                    ),
                    legend=alt.Legend(title=None),
                ),
                tooltip=[
                    alt.Tooltip("hora:Q", title="Hora del año"),
                    alt.Tooltip("variable:N", title="Variable"),
                    alt.Tooltip("valor:Q", title=etiqueta_secundaria),
                ],
            )
        )
        capas.append(grafica_secundaria)

    return (
        alt.layer(*capas)
        .resolve_scale(y="independent", color="independent")
        .properties(title=titulo, width=900, height=450)
        .configure_axis(grid=True)
    ).interactive()


# Carga de datos y configuracion del modelo
precios_energia_df = cargar_datos(url_precios_energia)
precios_excedentes_df = cargar_datos(url_precios_excedentes)
demanda_df = cargar_datos(url_demanda)

precios_energia_kWh = precios_energia_df["value"].astype(float).truediv(1000).tolist()
assert len(precios_energia_kWh) == 8760, "El archivo de precios de energía no tiene 8760 valores."
precios_excedentes_kWh = precios_excedentes_df[precios_excedentes_df['geoid']==8742]["value"].astype(float).truediv(1000).tolist()
assert len(precios_excedentes_kWh) == 8760, "El archivo de precios de excedentes no tiene 8760 valores."
demanda_kwh = demanda_df["value"].astype(float).truediv(100)
demanda_kwh = np.log10(demanda_kwh).tolist()  # Aplicar logaritmo base 10 a la demanda
assert len(demanda_kwh) == 8760, "El archivo de demanda no tiene 8760 valores."

tmy_aguimes, tmy_metadata = cargar_tmy_pvgis(tuple(lat_long))
recurso_pysam = convertir_recurso_pysam(tmy_aguimes, tmy_metadata)

resultados_simulacion = simulacion(
    nombre_modelo,
    datos_sensibilidad,
    config_tarifas,
    config_bateria,
    config_FV,
    config_costes_instalacion,
    config_costes_bateria,
    recurso_pysam,
    demanda_kwh,
    precios_energia_kWh,
    precios_excedentes_kWh,
)

vars_planta = ["system_capacity","tilt","kwh_per_kw", "capacity_factor"]
vars_financiacion = ["lcoe_nom","lcoe_real", "npv"]
vars_bateria = ["batt_simple_kwh"]

datos_grafica = resultados_economicos(resultados_simulacion,vars_planta,vars_financiacion,vars_bateria)

# HEADER

def set_header():
    st.markdown(f"""
        <style>
            .dash-header {{
                background-color: {HEADER_BLUE};
                padding: 1.25rem 1.5rem;
                border-radius: 8px;
                margin-bottom: 1.5rem;
            }}
            .dash-header h1 {{ color: #ffffff; margin: 0; padding: 0; font-size: 2rem; }}
            .dash-header p {{ color: #cde2fb; margin: 0.25rem 0 0 0; }}
        </style>
        <div class="dash-header">
            <h1>PREVIA-FV Dashboard</h1>
            <p>Datos tecnoeconomicos</p>
        </div>
    """, unsafe_allow_html=True)



# CREATE PAGE
st.set_page_config(page_title="Visor PREVIA-FV", layout='wide')
set_header()
# SIDEBAR
with st.sidebar:
    st.header('Datos Base:')
 
    st.subheader('Configuración')
    with st.container(border=True):
        valores_configuracion = [
            ("batt_simple_kw", config_bateria["batt_simple_kw"], "kW"),
            ("azimuth", config_FV["azimuth"], "°"),
            (
                "total_installed_cost",
                config_costes_instalacion["total_installed_cost"],
                "€",
            ),
            (
                "battery_per_kWh",
                config_costes_bateria["battery_per_kWh"],
                "€/kWh",
            ),
        ]
        for nombre_variable, valor, unidad in valores_configuracion:
            columna_nombre, columna_valor = st.columns([2, 1])
            columna_nombre.caption(nombre_variable)
            columna_valor.write(f"{valor} {unidad}")

    st.divider()

    st.subheader('Localización')
    geo_loc = pd.DataFrame({"lat": [lat_long[0]], "lon": [lat_long[1]]})
    mapa_geoloc(geo_loc, "Ubicación de la instalación" )

# MAIN SECTION
st.subheader('Viabilidad economica')

col1,col2 = st.columns(2)
with col1:
    st.header("LCOE")
    st.altair_chart(
        grafica_comparativa_lcoe(datos_grafica, "lcoe_nom", "Q"),
        use_container_width=True,
    )
with col2:
    st.header("NPV") 
    st.altair_chart(
        grafica_comparativa_lcoe(datos_grafica, "npv", "Q"),
        use_container_width=True,
    )

st.divider()

st.subheader('Viabilidad técnica')

col21,col22,col23 = st.columns(3)

with col21:
    st.header("")
    potencia_FV = st.selectbox('Potencia FV', list(datos_sensibilidad["system_capacity"]), key='power_value')
with col22:
    st.header("")
    capacidad_bat = st.selectbox('Capacidad Bateria', list(datos_sensibilidad["batt_simple_kwh"]), key='capacity_value')
with col23:
    st.header("")
    angulo_FV = st.selectbox('Angulo FV', list(datos_sensibilidad["tilt"]), key='tilt_value')

escenario = f"sensibilidad_PV_{potencia_FV}_tilt_{angulo_FV}_batt_{capacidad_bat}"
datos_grafica_horaria = resultados_simulacion[escenario]
st.altair_chart(
    yearly_data_altair(
        result=datos_grafica_horaria,
        componente_eje_principal="bateria",
        vars_eje_principal=["gen","grid_power","batt_power"],
        titulo="Potencia Generada",
        etiqueta_eje_principal="kW",
    ),
    use_container_width=True,
)
datos_grafica_horaria = resultados_simulacion[escenario]
st.altair_chart(
    yearly_data_altair(
        result=datos_grafica_horaria,
        componente_eje_principal="bateria",
        vars_eje_principal=["batt_SOC", "batt_DOD"],
        titulo="Estado de carga de batería",
        etiqueta_eje_principal="%",
    ),
    use_container_width=True,
)

end = True
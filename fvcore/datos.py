
import pandas as pd
import pvlib

HORAS_ANO_NO_BISIESTO = 8760


def PVGIS_tmy(lat_long, outputformat="csv", **kwargs):
    latitude, longitude = lat_long[0], lat_long[1]
    try:
        df, metadata = pvlib.iotools.get_pvgis_tmy(
            latitude,
            longitude,
            outputformat=outputformat,
            map_variables=True,
            **kwargs,
        )
    except:
        print("Failed to download weather data from PVGIS")
    return df, metadata


def PVGIS_a_recurso_pysam(
    tmy: pd.DataFrame,
    metadata: dict,
) -> dict:
    """Convierte un TMY de PVGIS al diccionario esperado por PySAM.

    Las series se mantienen en UTC y tienen 8760 valores horarios.
    """
    if not isinstance(tmy, pd.DataFrame):
        raise TypeError("El TMY debe ser un pandas.DataFrame")
    if len(tmy) != HORAS_ANO_NO_BISIESTO:
        raise ValueError(
            f"El TMY debe tener {HORAS_ANO_NO_BISIESTO} filas; recibido: {len(tmy)}"
        )

    columnas_requeridas = {"temp_air", "ghi", "dni", "dhi"}
    faltantes = columnas_requeridas.difference(tmy.columns)
    if faltantes:
        raise ValueError(
            "Faltan columnas meteorológicas requeridas por PySAM: "
            + ", ".join(sorted(faltantes))
        )

    if not isinstance(tmy.index, pd.DatetimeIndex):
        raise ValueError("El índice del TMY debe ser un pandas.DatetimeIndex")

    if tmy.index.tz is None:
        fechas = tmy.index.tz_localize("UTC")
    else:
        fechas = tmy.index.tz_convert("UTC")

    inputs = metadata.get("inputs", {})
    latitud = inputs.get("latitude", metadata.get("latitude"))
    longitud = inputs.get("longitude", metadata.get("longitude"))
    if latitud is None or longitud is None:
        raise ValueError("Los metadatos deben incluir latitud y longitud")

    latitud = float(latitud)
    longitud = float(longitud)
    elevacion = float(inputs.get("elevation", metadata.get("elevation", 0.0)))

    columnas_numericas = ["temp_air", "ghi", "dni", "dhi", "wind_speed", "wind_direction", "relative_humidity", "pressure"]
    for columna in columnas_numericas:
        if columna in tmy.columns and tmy[columna].isna().any():
            raise ValueError(f"La columna meteorológica '{columna}' contiene valores nulos")

    return {
        "lat": latitud,
        "lon": longitud,
        "tz": 0,
        "elev": elevacion,
        "year": fechas.year.astype(int).tolist(),
        "month": fechas.month.astype(int).tolist(),
        "day": fechas.day.astype(int).tolist(),
        "hour": fechas.hour.astype(int).tolist(),
        "minute": fechas.minute.astype(int).tolist(),
        "gh": tmy["ghi"].clip(lower=0).astype(float).tolist(),
        "dn": tmy["dni"].clip(lower=0).astype(float).tolist(),
        "df": tmy["dhi"].clip(lower=0).astype(float).tolist(),
        "tdry": tmy["temp_air"].astype(float).tolist(),
        "wspd": tmy.get("wind_speed", pd.Series(0.0, index=tmy.index)).astype(float).tolist(),
        "wdir": tmy.get("wind_direction", pd.Series(0.0, index=tmy.index)).astype(float).tolist(),
        "rhum": tmy.get("relative_humidity", pd.Series(0.0, index=tmy.index)).astype(float).tolist(),
        "pres": tmy.get("pressure", pd.Series(101325.0, index=tmy.index)).astype(float).tolist(),
    }

def PVGIS_horario(latitud, longitud, inicio=None, fin=None):
    latitude, longitude = latitud, longitud
    df, metadata = pvlib.iotools.get_pvgis_tmy(latitude, longitude, start=inicio, end=fin, map_variables=True)
    return df, metadata

def PVGIS_horizonte(latitud, longitud, url='https://re.jrc.ec.europa.eu/api/', **kwargs):
    latitude, longitude = latitud, longitud
    df = pvlib.iotools.get_pvgis_horizon(latitude, longitude, url=url, **kwargs)
    return df
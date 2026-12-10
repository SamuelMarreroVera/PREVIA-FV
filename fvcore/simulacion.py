import json
import logging
import PySAM.Pvwattsv8 as pv
import PySAM.Grid as gr
import PySAM.Utilityrate5 as ur
import PySAM.Cashloan as co
import PySAM.Battwatts as bat


logger = logging.getLogger(__name__)


def cargar_modelo_default(nombre_modelo):
    """
    Carga un modelo de PySAM con valores por defecto.

    Returns:
        dict: Un diccionario que contiene los modelos de PySAM con valores por defecto.
    """

    try:
        print(f"Cargando modelo: {nombre_modelo}")
        modelo_defecto = {
                    "planta": pv.default(nombre_modelo)}
        modelo_defecto ["red"] = gr.from_existing(modelo_defecto["planta"], nombre_modelo)
        modelo_defecto["bateria"] = bat.from_existing(modelo_defecto["planta"], nombre_modelo)
        modelo_defecto ["tarifas"] = ur.from_existing(modelo_defecto["planta"], nombre_modelo)
        modelo_defecto ["financiacion"] = co.from_existing(modelo_defecto["planta"], nombre_modelo)
    except Exception as exc:
        logger.error(
            "No se pudo cargar el modelo PySAM '%s': %s", nombre_modelo, exc
        )
        raise

    return modelo_defecto

def ejecutar_modelo(modelo_dict):
    """
    Ejecuta un modelo de PySAM.

    Args:
        modelo_dict (dict): Un diccionario que contiene los modelos de PySAM.

    Returns:
        dict: Un diccionario con los resultados de la simulación.
    """
    # Ejecutar el modelo de planta
    print("Ejecutando el modelo de planta...")
    try:
        modelo_dict["planta"].execute()
    except Exception as exc:
        logger.error("Error al ejecutar el modelo de planta: %s", exc)
        raise
    
    print("Ejecutando el modelo de bateria...")
    try:
        modelo_dict["bateria"].execute()
    except Exception as exc:
        logger.error("Error al ejecutar el modelo de bateria: %s", exc)
        raise
    

    # Ejecutar el modelo de red
    print("Ejecutando el modelo de red...")
    try:
        modelo_dict["red"].execute()
    except Exception as exc:
        logger.error("Error al ejecutar el modelo de red: %s", exc)
        raise
    
    # Ejecutar el modelo de tarifas
    print("Ejecutando el modelo de tarifas...")
    try:
        modelo_dict["tarifas"].execute()
    except Exception as exc:
        logger.error("Error al ejecutar el modelo de tarifas: %s", exc)
        raise

    # Ejecutar el modelo de financiación
    print("Ejecutando el modelo de financiación...")
    try:
        modelo_dict["financiacion"].execute()
    except Exception as exc:
        logger.error("Error al ejecutar el modelo de financiación: %s", exc)
        raise

    # Recopilar resultados
    resultados = {
        "planta": modelo_dict["planta"].Outputs.export(),
        "bateria": modelo_dict["bateria"].Outputs.export(),
        "red": modelo_dict["red"].Outputs.export(),
        "tarifas": modelo_dict["tarifas"].Outputs.export(),
        "financiacion": modelo_dict["financiacion"].Outputs.export()
    }
    
    return resultados
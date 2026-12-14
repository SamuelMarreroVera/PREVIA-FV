# PREVIA-FV

Piloto para el prediseño y la evaluación técnico-económica de instalaciones
fotovoltaicas de autoconsumo, con o sin batería. El proyecto combina datos
meteorológicos de PVGIS, simulaciones de PySAM y datos de elaboración propia a partir de ESIOS. Además, incluyeuna interfaz exploratoria en
Streamlit.

> **Estado:** prueba de concepto. Los resultados y supuestos económicos aún
> requieren validación frente a SAM y a estudios manuales. La interfaz y el
> núcleo disponibles en este repositorio cubren solo una parte del alcance
> previsto.

![Vista del Dashboard PREVIA-FV](images/dashboard.jpg)

## Objetivo

Reducir el trabajo manual de analizar configuraciones fotovoltaicas y facilitar
la comparación de producción y algunos indicadores técnicos y financieros.
El diseño previsto contempla viviendas y pymes en España, pero el código actual
está centrado en un caso de demostración y no debe considerarse una herramienta
de diseño o asesoramiento definitivo.

## Características disponibles

- Obtención de un año meteorológico típico (TMY) de PVGIS mediante `pvlib`.
- Conversión de los datos TMY al formato de recurso solar requerido por PySAM.
- Creación y ejecución de modelos de PySAM basados en la configuración
  `PVWattsBatteryResidential`, con planta FV, batería, red, tarifas y
  financiación.
- Barrido de sensibilidad configurado en `main.py`: cinco valores de pontecia de la planta FV,
  tres inclinaciones y cuatro capacidades de batería (60 combinaciones).
- Panel Streamlit para explorar el caso de demostración y seleccionar una
  combinación.
- Gráficas comparativas de LCOE y NPV, y gráficas horarias de resultados
  eléctricos y de batería.
- Datos horarios CSV de demanda y precios utilizados para el caso de
  demostración.

La aplicación presenta resultados exportados por los módulos PySAM. En el
estado actual no hay una capa económica española independiente que implemente
completamente periodos tarifarios, compensación simplificada o batería virtual.
Esas capacidades forman parte del alcance previsto, no de lo que hoy se puede
dar por validado.

## Flujo general

1. Se leen los CSV de demanda y precios del caso.
2. Se obtiene el TMY de PVGIS y se adapta a la estructura de PySAM.
3. Se ejecuta el barrido de configuraciones FV y batería.
4. Se recogen las salidas de PySAM y se calculan los datos para las gráficas.
5. Los selectores permiten consultar las series horarias de una combinación.

## Estructura del repositorio

```text
PREVIA-FV/
├── main.py                 # Orquestación de datos, simulación y panel Streamlit
├── fvcore/
│   ├── datos.py            # PVGIS y conversión del TMY para PySAM
│   └── simulacion.py       # Creación y ejecución de modelos PySAM
├── images		              # Imagen para README.md
├── ejemplo_uso.ipynb       # Notebook de exploración
└── requirements.txt        # Dependencias principales fijadas
```

La arquitectura prevista separa también economía, análisis y modelos. Esos
módulos todavía no aparecen como archivos independientes en la estructura
actual.

## Requisitos e instalación

El proyecto está pensado para Python 3.12. En Windows, se puede preparar un
entorno virtual así:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`requirements.txt` fija, entre otras, las versiones de `nlr-pysam`, `pvlib`,
`streamlit`,`pandas`, `numpy`, `altair` y `matplotlib`. 

## Modos de uso

### Interfaz Streamlit

El punto de entrada previsto es:

```powershell
streamlit run main.py
```

La aplicación usa el caso de demostración definido en `main.py` y los ficheros
de `data/`; no ofrece todavía un flujo general para cargar y configurar nuevos
proyectos desde la interfaz.

### Notebook

Se puede abrir `ejemplo_uso.ipynb` en un entorno Jupyter para explorar el flujo
de cálculo.

### Uso desde Python

Las funciones de datos y simulación pueden importarse desde `fvcore`, por
ejemplo `PVGIS_tmy`, `PVGIS_a_recurso_pysam`, `cargar_modelo_default` y
`ejecutar_modelo`. La configuración de todas las entradas del modelo debe
realizarse antes de ejecutarlo y respetando el orden de PySAM; los modelos no
se ejecutan correctamente solo con llamar a `ejecutar_modelo`.

## Pasos futuros

- Implementar configuracion de modelos desde archivos JSON.
- Implementar la gestión de simulaciones
- Añadir herramientasde visualizacion y análisis

## Documentación de contexto

- [Contexto de la aplicación](docs/context/APP_CONTEXT.md)
- [Referencia técnica de PySAM](docs/context/PYSAM_CONTEXT.md)
- [Referencia técnica de pvlib](docs/context/PVLIB_CONTEXT.md)

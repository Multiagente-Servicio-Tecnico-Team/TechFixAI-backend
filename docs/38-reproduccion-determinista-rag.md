# 38. Anexo: auditoría reproducible de la evaluación RAG

## Entregable

[Abrir el notebook de auditoría](38-auditoria-rag/TechFixAI_RAG_Auditoria.ipynb). El archivo `.ipynb` incorpora la evidencia congelada: no es necesario subir otro ZIP a Colab. En Colab se puede abrir desde **Archivo → Abrir notebook → GitHub**, indicando el repositorio `Multiagente-Servicio-Tecnico-Team/TechFixAI-backend` y la rama `eval/rag-baseline`. Después, ejecutar las celdas en orden. El repositorio y las dependencias del lock se descargan por Internet; la auditoría no llama a Groq ni pide claves.

La [ejecución compartida en Colab](https://colab.research.google.com/drive/1js8WpcgDuT839Sxgqj4vhBl_4zXuKuxU#scrollTo=NkJX4c0zoxJ3) permite consultar las salidas ya visibles. La copia versionada conserva exactamente el notebook descargado, incluidas sus salidas ya ejecutadas. Quien evalúe puede consultarlas y ejecutar de nuevo las celdas en un entorno nuevo.

El notebook fija el commit fuente `f274d2b0328e6780cada2804514a3470c96e9614`. Si no está disponible, se detiene. Comprueba el SHA-256 del dataset y del lock, los 30 IDs, las fuentes y el snapshot histórico, y la coherencia entre JSON, CSV, resumen e informe. Para las diferencias de finales de línea entre Windows y Colab crea snapshots verificables sin editar `app/`. Recalcula las métricas textuales que admiten respuestas y referencias guardadas. Los puntajes del juez Ragas se cotejan contra los valores por caso **ya almacenados**: no se vuelve a ejecutar el juez ni se generan respuestas.

## Resultados de la corrida congelada

| Indicador | Valor | Denominador |
| --- | ---: | ---: |
| Cobertura técnica | 17/20 = 85 % | 20 consultas técnicas contestables |
| Cobertura FAQ | 8/8 = 100 % | 8 FAQ contestables |
| Cobertura total | 25/28 = 89,29 % | 28 consultas contestables |
| Context Precision | 0,9600 | 25 casos con contexto |
| Context Recall | 0,9520 | 25 casos con contexto |
| Faithfulness | 0,9044 | 25 casos con contexto |
| Factual Correctness F1 | 0,5612 | 25 casos |
| Response Relevancy | 0,6829 | 25 consultas contestables con respuesta |
| BLEU-4 | 22,8916 | 25 casos |
| ROUGE-L F1 | 0,4251 | 25 casos |

Estas cifras describen la corrida guardada, no una nueva inferencia. El promedio de Response Relevancy anterior de 0,6566 sobre 26 filas incluía un control; en este anexo se excluyen los controles fuera del corpus. El notebook calcula las tablas desde `results.json` y `summary.json`, sin escribir los puntajes como constantes en sus celdas.

## Evidencia para el informe técnico

La auditoría local previa registrada en este repositorio obtuvo `verification = PASS`, 30 casos y 11 checks en `PASS`. Para documentar una ejecución independiente, capturar en Colab la salida de los checks y las tablas de métricas. El propio notebook imprime al final las rutas de `verification-replayed.json`, `results.json`, `results.csv` y `report.md`.

SHA-256 del notebook incorporado: `486b054fbc508e0de4923e953ca10e95ac13523627147929bff6878268addc73`. SHA-256 del ZIP de evidencia que contiene: `ccb4a327f080e89de46c347ed950a69c534131d22c0db9d6de569f8eeb5f865c`. La evidencia se extrae en `/content/TechFixAI-repro/.local/ragas/`, sin carpeta intermedia. La carpeta `.local` permanece fuera de Git.

**Alcance:** se audita offline una línea base de 30 casos del recuperador y las respuestas guardadas. Esto no demuestra que una nueva ejecución del generador 20B o del juez 120B vaya a producir idénticas respuestas o puntajes, ni constituye una evaluación integral del backend FastAPI o de los tres patrones de agentes.

## Relación con la documentación existente

Este anexo integra la entrega Colab en la tarea 38 de reproducción determinista de la línea base RAG; reemplaza las instrucciones de subir un ZIP aparte. El notebook incluye el verificador y la evidencia, por lo que no depende de publicar los cambios locales pendientes de `rag_eval/verify_baseline.py`. Conserva el commit fuente fijado y verifica el snapshot histórico del recuperador.

BLEU, ROUGE, los conteos y los agregados son deterministas con los archivos y versiones fijados. Los puntajes Ragas se auditan y promedian desde los valores guardados. Una nueva inferencia se debe identificar como otra corrida.

## Validación de esta entrega

Las celdas de extracción, comprobación de fuentes, verificación offline y tablas se ejecutaron localmente con la evidencia incrustada, una copia de las fuentes del commit fijado y el entorno `.venv-ragas` existente: 30 casos y 11 comprobaciones en `PASS`. Se usó UTF-8 en Windows. No se ejecutó una sesión de Colab ni se reinstalaron las dependencias; el clon y la instalación del lock quedan a cargo de las celdas de preparación en Colab. JSON, sintaxis Python, hashes del ZIP y su manifiesto, hash del notebook, enlaces relativos y ausencia de duplicados comprobados. No se hicieron llamadas a Groq ni se modificaron las fuentes o los resultados congelados del proyecto.

El archivo se publica sin modificar sus bytes, con el nombre `TechFixAI_RAG_Auditoria.ipynb`. La celda de clonado conserva la URL histórica del repositorio de origen y exige el commit fijado; el notebook publicado se aloja en el repositorio del equipo.

# Pruebas de evaluación RAG de TechFixAI

La entrega final es la corrida congelada `baseline-v1-final`, con 30 casos procesados. Este README reúne escenario, datos técnicos, código de prueba, salidas y resultados. Los apartados históricos posteriores conservan el procedimiento de desarrollo; sus estados parciales no describen el cierre final.

## Escenario de prueba

Se evalúan recuperación documental y respuestas de diagnóstico técnico del patrón jerárquico y de la FAQ compartida: 20 consultas técnicas contestables (dos formulaciones para diez casos), ocho FAQ contestables y dos controles fuera del corpus. El [dataset](dataset_project.json) conserva preguntas, referencias y fuentes verificadas.

No se evalúan el chat HTTP completo, los tres grafos de agentes, tickets, pagos, inventario ni escrituras PostgreSQL. La auditoría de esta entrega lee respuestas y puntajes ya guardados; no genera respuestas ni vuelve a ejecutar el juez Ragas.

## Datos técnicos de la corrida final

| Dato | Configuración |
| --- | --- |
| Commit fuente | `f274d2b0328e6780cada2804514a3470c96e9614` |
| Generador | `openai/gpt-oss-20b`, transporte del backend con `create_model`/`ChatGroq` |
| Juez | `openai/gpt-oss-120b` |
| Recuperación | Línea base léxica; umbral predeterminado `0.34` |
| Dataset | 30 casos: 28 contestables y dos controles |
| Entorno local validado | Python 3.13 y Ragas 0.4.3; versiones exactas en el [lock](requirements-lock.txt) |
| Métricas | Context Precision, Context Recall, Faithfulness, Factual Correctness F1, Response Relevancy, BLEU y ROUGE |

Response Relevancy utiliza embeddings multilingües locales. Las dependencias de evaluación están separadas de los requisitos principales del backend. La corrida histórica con generador 120B se documenta aparte y no se mezcla con estos resultados.

## Código de prueba y ejecución de la entrega

| Archivo | Función |
| --- | --- |
| [baseline.py](baseline.py) | Generar/reanudar y puntuar por grupos con caché |
| [baseline_state.py](baseline_state.py) | Validar procedencia, selección y elegibilidad de casos |
| [extended_metrics.py](extended_metrics.py) | Métricas Ragas adicionales y embeddings |
| [text_metrics.py](text_metrics.py) | BLEU de corpus y ROUGE por caso |
| [baseline_report.py](baseline_report.py) | Agregados e informes JSON, CSV y Markdown |
| [verify_baseline.py](verify_baseline.py) | Auditoría offline de hashes, casos, métricas textuales y reportes |
| [Pruebas aisladas](../tests/unit/rag/) | Regresiones de los componentes RAG y del evaluador |
| [Notebook con salidas ejecutadas](../docs/42-auditoria-rag/TechFixAI_RAG_Auditoria.ipynb) | Evidencia incorporada y auditoría reproducible en Colab |

Para revisar la entrega, abrir el notebook desde GitHub en Colab y ejecutar sus celdas en un entorno nuevo. Conserva las salidas ejecutadas y contiene el ZIP de evidencia: **no requiere subir otro archivo**. Fija el commit fuente y verifica el ZIP y su manifiesto. Necesita Internet para clonar e instalar dependencias; la auditoría no pide claves ni llama a Groq.

Para auditar en Windows con el entorno del lock instalado y la evidencia extraída en la raíz del repositorio:

```powershell
.\.venv-ragas\Scripts\python.exe -m rag_eval.verify_baseline `
  --run .local/ragas/baseline-v1-final `
  --source-snapshot "app/rag/retriever.py=.local/ragas/threshold-20261113/original_shared_retriever.py" `
  --output .local/ragas/baseline-v1-replay/verification.json
```

Los archivos de `.local` están incorporados en el notebook, no publicados como archivos sueltos. En Linux, el notebook prepara snapshots verificables si difieren los finales de línea. Procedimiento y hashes en el [anexo 42](../docs/42-reproduccion-determinista-rag.md). No ejecutar generación ni puntuación sobre la corrida congelada para auditar esta entrega.

## Salidas y resultados finales

| Salida | Contenido |
| --- | --- |
| `.local/ragas/baseline-v1-final/results.json` | Respuestas, contextos, referencias, métricas y procedencia por caso |
| `.local/ragas/baseline-v1-final/results.csv` | Resultados tabulados por caso |
| `.local/ragas/baseline-v1-final/summary.json` | Agregados por categoría y totales |
| `.local/ragas/baseline-v1-final/report.md` | Informe de la corrida |
| `.local/ragas/baseline-v1-replay/verification-replayed.json` | Manifiesto de la auditoría del notebook |

La salida guardada del notebook muestra:

```text
verification = PASS
cases = 30
source_commit = f274d2b0328e6780cada2804514a3470c96e9614
generator = openai/gpt-oss-20b | judge = openai/gpt-oss-120b
```

Las once comprobaciones de dataset, IDs, fuentes, evaluador, código de métricas, lock, ROUGE, agregados, resumen, CSV e informe terminaron en `PASS`. El comando Windows anterior guarda `verification.json`; el notebook guarda `verification-replayed.json` para su nueva auditoría.

| Indicador | Resultado | Base |
| --- | ---: | --- |
| Cobertura técnica | 17/20 = 85 % | 20 consultas técnicas contestables |
| Cobertura FAQ | 8/8 = 100 % | Ocho FAQ contestables |
| Cobertura total | 25/28 = 89,29 % | 28 consultas contestables |
| Context Precision | 0,9600 | 25 casos con contexto |
| Context Recall | 0,9520 | 25 casos con contexto |
| Faithfulness | 0,9044 | 25 casos con contexto |
| Factual Correctness F1 | 0,5612 | 25 casos |
| Response Relevancy | 0,6829 | 25 casos contestables con respuesta |
| BLEU-4 | 22,8916 | Corpus de 25 casos; escala 0–100 |
| ROUGE-L F1 | 0,4251 | 25 casos; escala 0–1 |

Los 30 casos están procesados: 25 contestables con respuesta, tres contestables sin contexto y dos controles. Las métricas no aplicables no se convierten en ceros. Response Relevancy excluye controles; el agregado histórico `0,6566` sobre 26 filas incluía uno y no es el valor de la tabla final.

Validación local registrada el 2026-12-06: **57 pruebas aisladas de RAG aprobadas en la rama original** y **11/11 comprobaciones offline PASS**. Son validaciones distintas: las pruebas aisladas no sustituyen la evaluación de respuestas. Para ejecutar la suite local: `.\.venv-ragas\Scripts\python.exe -m pytest -q tests/unit/rag`.

## Límites de la entrega final

La auditoría recalcula BLEU, ROUGE, conteos y agregados; verifica los puntajes Ragas almacenados sin volver a inferirlos. No garantiza respuestas o puntajes idénticos en otra ejecución de los modelos. Las referencias sintéticas no tienen revisión humana independiente y la FAQ es demostrativa: se mide fidelidad al corpus, no veracidad comercial. Las diferencias de longitud entre referencias y respuestas influyen en las métricas textuales.

## Historial y desarrollo del evaluador

### Integración con `develop`

Las tareas 37/38 de RAG en `eval/rag-baseline` se renumeraron a 41/42 para respetar la documentación existente del equipo. El notebook conserva exactamente sus bytes, sus salidas y el commit histórico fijado. Audita esa corrida congelada; no representa una nueva medición de los cambios posteriores de `develop`.

Se conserva todo el código de `app/` de `develop`, incluido su recuperador. El experimento `threshold_experiment.py` y sus pruebas se conservan en la rama original, fuera de esta integración, porque necesitan una modificación del recuperador compartido. Las pruebas del evaluador final se incorporan sin modificaciones. Los ejemplos genéricos `rag.py` y `evals.py` de la rama original tampoco se añaden al backend.

Si se invoca el verificador directamente sobre fuentes actuales distintas de las registradas en la corrida, debe fallar al comprobar los hashes. Para reproducir el resultado histórico, usar el notebook con el commit fijado y la evidencia incorporada.

Validación de integración el 2026-12-09 en Ubuntu 24.04/WSL y Python 3.13.18: **50 pruebas RAG y 125 contratos aprobados**; replay del notebook con **30 casos y 11/11 comprobaciones PASS**. La suite general conserva exactamente los tres fallos y cinco errores reproducidos en `develop`, sin fallos nuevos. Detalle y comparación en el [anexo 42](../docs/42-reproduccion-determinista-rag.md#validación-de-la-integración-2026-12-09) y su [resumen JSON](../docs/42-auditoria-rag/validacion-integracion.json).

Evalúa componentes RAG existentes en este repositorio. No ejecuta el chat HTTP, tickets, pagos, inventario ni escrituras PostgreSQL.

Para la evaluación actual con Ragas, BLEU y ROUGE usa `python -m rag_eval.baseline`. Los comandos completos y resultados están en [la guía 37](../docs/41-evaluacion-automatica-rag.md).

## Evaluador histórico de las tareas 34 y 36 (desde la raíz)

```powershell
.\.venv-ragas\Scripts\python.exe -m rag_eval.evaluate_project --dry-run
.\.venv-ragas\Scripts\python.exe -m rag_eval.evaluate_project --model openai/gpt-oss-120b
```

La primera orden no usa red ni necesita clave. La segunda usa `GROQ_API_KEY` y `GROQ_MODEL` ya configurados en el proyecto. Se ha autorizado enviar a Groq las preguntas sintéticas y los fragmentos/referencias de manuales técnicos y FAQ; no utilizar conversaciones reales de clientes en este dataset.

Para una prueba breve:

```powershell
.\.venv-ragas\Scripts\python.exe -m rag_eval.evaluate_project --only technical_01_short faq_payments
```

## Reanudar y evitar cargos repetidos

Cada corrida crea `.local/ragas/project-<fecha UTC>/` con `results.json`, `results.csv` y `report.md`. Reanudar la misma configuración:

```powershell
.\.venv-ragas\Scripts\python.exe -m rag_eval.evaluate_project --model openai/gpt-oss-120b --resume .local/ragas/project-REEMPLAZAR
```

Al reanudar se omiten los casos ya completados y se conservan las métricas válidas de casos con errores. La caché local de respuestas usa el hash del modelo, parámetros y petición, sin claves; un cambio de petición obliga a evaluarla de nuevo. Se verifica que dataset, fuentes, código y versiones coincidan con la corrida. No modificar los resultados JSON a mano.

## Qué se evalúa

- Diagnóstico: `make_knowledge_retrieval_agent`, `MarkdownKnowledgeRetriever` y `make_technical_support_agent` del patrón jerárquico. Se evalúa el texto de diagnóstico provisional, no la cotización final.
- FAQ: `MarkdownFaqRetriever` y `answer_faq`, compartidas por el proyecto.
- Transporte: puente local con el SDK compatible OpenAI de Groq. Reutiliza los prompts y funciones de negocio existentes, pero no la orquestación completa ni la clase ChatGroq.
- Juez: Ragas 0.4.3 con Faithfulness, ContextPrecision y ContextRecall estándar; salida JSON Schema estricta, `reasoning_effort=low`, máximo 4096 tokens y reintentos limitados solo para errores transitorios. No se reemplazan las métricas ni se cambia el ranking para elevar resultados.

## Dataset y límites

`dataset_project.json` contiene 30 casos: dos formulaciones para los diez casos técnicos, ocho FAQ y dos controles fuera del corpus. Las referencias se extraen de los documentos; el loader verifica extractos y hashes. No hubo revisión humana independiente. La FAQ se declara demostrativa en su fuente: se mide fidelidad al corpus, no veracidad comercial.

Los casos contestables sin contexto permanecen visibles y sus métricas quedan nulas. Siempre informar cobertura y número de casos puntuables junto con las medias. El mismo modelo genera y juzga: existe sesgo y una puntuación alta no certifica verdad ni calidad integral del chat. Las métricas de recuperación se calculan aunque falle la generación, cuando hay contexto.

## Dependencias y pruebas

El entorno validado usa Python 3.13. Las versiones exactas están en `requirements-lock.txt` (UTF-8). Para recrearlo en Windows compatible:

```powershell
python -m venv .venv-ragas
.\.venv-ragas\Scripts\python.exe -m pip install -r rag_eval/requirements-lock.txt
.\.venv-ragas\Scripts\python.exe -m pip check
.\.venv-ragas\Scripts\python.exe -m pytest -q tests/unit/rag/test_ragas_evaluation.py
```

No es necesario activar el entorno. Las dependencias están separadas del backend. No desactivar controles de seguridad de Windows; la combinación validada incluye PyArrow 19.0.1, datasets 4.0.0 y langchain-community 0.3.31.

## Archivos históricos

`rag.py`, `evals.py` y `evals/` proceden del quickstart de Ragas: no son la integración con TechFixAI. `prueba_rag.py`, `dataset_techfix.json` y `evaluate_techfix.py` conservan el piloto inicial de siete casos con un prompt de prueba. Sus cifras no son directamente comparables con la evaluación de componentes reales. La documentación vigente y la evidencia están en `docs/34-evaluacion-rag-ragas.md`.

Response Relevancy no formaba parte de la configuración histórica de las tareas 34 y 36. La entrega final sí la incluye, con embeddings locales y resultados en la tabla anterior.
## Perfil utilizado y cuota

En la corrida histórica de la tarea 34, el backend conservó `openai/gpt-oss-20b`, pero se agotó su cuota diaria y se autorizó usar `openai/gpt-oss-120b` para generación y juicio solo en la evaluación. No atribuir esas cifras históricas a 20B. La entrega final de la tarea 42 usa generador 20B y juez 120B, como indica su tabla de datos técnicos.

Para evaluar exactamente el modelo configurado en el backend, omitir `--model` cuando disponga de cuota. `--judge-model` permite declarar un juez distinto. Una cuota diaria agotada produce salida 2, guarda la evidencia y detiene nuevos intentos. No se cambia de modelo automáticamente.

Los prompts del juez conservan las instrucciones y fórmulas originales de las métricas Ragas, pero omiten los ejemplos few-shot ajenos al corpus para reducir consumo. Este perfil se registra en metadatos; no es idéntico al del piloto inicial. No se recortan las preguntas, respuestas o contextos reales evaluados.
## Propuesta de recuperación no aplicada

Para revisar el experimento local sin tocar app/rag ni usar Groq: ejecutar .\.venv-ragas\Scripts\python.exe -m rag_eval.compare_retrieval desde la raíz. La propuesta vive en retrieval_candidate.py y no es utilizada por evaluate_project.py ni por el servidor. Comparación y límites en docs/35-propuesta-local-recuperacion-rag.md.


## Evaluar lo que usa el proyecto (sin aplicar la propuesta)

En la tarea 36 se utilizó --generator-transport backend --judge-model openai/gpt-oss-120b con evaluate_project.py, reutilizando create_model/ChatGroq. La corrida 20B estuvo inicialmente parcial por cuota diaria; ese estado histórico no describe la entrega final completa. Context Precision y Context Recall se verificaron con juicios idénticos en caché mediante evaluate_current_retrieval.py, sin mezclar respuestas 120B. Comandos y resultados históricos: [guía 36](../docs/36-linea-base-rag-existente.md).

## Evaluación automática con generación y puntuación separadas

El CLI `python -m rag_eval.baseline` amplía este evaluador sin cambiar los componentes del backend. Incluye `audit`, `prepare-embeddings`, `generate` (también reanuda) y `score --group text|ragas|all`. `score --group text` calcula BLEU/ROUGE localmente; `--cache-only` prohíbe llamadas nuevas al juez Ragas. Los resultados permanecen en `.local/ragas`.

Guía de instalación, comandos PowerShell, procedencia y resultados: [docs/41-evaluacion-automatica-rag.md](../docs/41-evaluacion-automatica-rag.md). Dataset y evaluadores históricos conservados; las respuestas 120B no se mezclan con la línea base del generador 20B.

Auditoría offline de una corrida congelada (sin nuevas llamadas al juez): `python -m rag_eval.verify_baseline`. Guía de reproducción y archivos que se deben adjuntar: [docs/42-reproduccion-determinista-rag.md](../docs/42-reproduccion-determinista-rag.md).


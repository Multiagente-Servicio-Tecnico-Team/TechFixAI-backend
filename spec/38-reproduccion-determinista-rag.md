# Especificación 38: reproducción determinista de la línea base RAG

## Objetivo

Permitir que una persona externa audite y reproduzca, sin llamadas a proveedores, los resultados ya guardados de `baseline-v1-final`.

## Alcance

- Verificar los 30 IDs contra el dataset v2 y su hash.
- Verificar hashes de fuentes, evaluador, métricas y archivo de dependencias.
- Aceptar una copia congelada de una fuente original cuando la implementación actual haya cambiado y el artefacto tenga el hash esperado.
- Recalcular BLEU/ROUGE sobre las respuestas y referencias guardadas.
- Recalcular promedios Ragas a partir de los puntajes individuales guardados y confirmar CSV, JSON y Markdown.
- No regenerar respuestas ni invocar al juez remoto.

## Criterios de aceptación

1. La corrida original se lee sin modificarse.
2. El verificador emite `PASS` solo si dataset, IDs, hashes, puntajes y reportes concuerdan.
3. La salida registra que los puntajes Ragas son juicios guardados; no afirma que se hayan vuelto a inferir.
4. BLEU y ROUGE se calculan localmente de forma repetible sobre las mismas referencias y respuestas.
5. La corrida original del recuperador léxico puede verificarse con el snapshot cuyo SHA-256 se registró en la corrida.

## Límite

Una corrida nueva de GPT-OSS en Groq no garantiza respuestas o juicios idénticos. La reproducción exacta cubierta aquí es una auditoría offline de entradas, salidas y puntuaciones congeladas.

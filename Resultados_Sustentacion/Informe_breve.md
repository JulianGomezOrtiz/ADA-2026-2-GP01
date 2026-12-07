# Sustentación del Oráculo · GP01

Julián Gómez Ortiz

## Evidencia grupal

**Coordenadas.** Reproduje la búsqueda con las respuestas reales archivadas de Qwen3-1.7B. La configuración rol=5, estrategia=0, formato=0, estilo=1, cierre=3, temperatura=0.0 obtuvo **17/100** en la partición de búsqueda.

**Eliminación sucesiva.** La eliminatoria comenzó con 32 candidatos. La ganadora, rol=1, estrategia=1, formato=5, estilo=4, cierre=7, temperatura=0.0, acertó **5/100** con la semilla 20261205.

## Evidencia individual

La regla 1 parte de la ganadora de la eliminatoria y prueba mover un solo índice por vez, como girar un único selector de un tablero. Acepta las mejoras estrictas.

**Resultado parcial.** Con B = 280 reutilicé 180 consultas y evalué 100 casos nuevos al cambiar el rol de 1 a 0. El vecino empató en 5/100, por lo que conservé la ganadora. El presupuesto se agotó antes de completar el barrido. [Informe individual en Word](Sustentacion_individual_GP01.docx) · [Bitácora](resultados/individual-halving-pool-b29c2b41fa29/bitacora.jsonl).

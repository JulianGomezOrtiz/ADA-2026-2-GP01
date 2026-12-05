# Optimización de prompts bajo presupuesto de consultas

Universidad de Caldas · Análisis y Diseño de Algoritmos · GP01

## 1. Introducción y alcance

Buscamos una configuración de instrucciones para Qwen3-1.7B que aumente la proporción de respuestas que cumplen todas las reglas de su solicitud. Consultar al modelo es como reservar un turno de laboratorio: cada generación nueva consume parte del presupuesto, aunque se agrupe con otras en un lote. Medimos el costo en consultas únicas y distinguimos ese conteo del tiempo de pared y de la memoria de GPU. [Campaña real](../resultados/f3-coordenadas/campana.json).

La búsqueda por coordenadas encontró una configuración con **17 aciertos de 100** en búsqueda. Una vez congelada, obtuvo **14 aciertos de 87** en la validación visible. La primera cifra describe la mejor configuración encontrada en la corrida. Probar un óptimo exige enumerar todo el espacio pertinente o certificar las ramas descartadas con cotas válidas. La prueba de complejidad usa un evaluador exacto de un problema generalizado. El simulador permite aislar causas como la interacción entre ranuras, y la campaña en GPU mide el comportamiento del modelo fijo. [Selección](../resultados/f5-final/seleccion.json) · [Resultado de búsqueda](../resultados/f3-coordenadas/coordenadas/resultado.json) · [Validación](../resultados/f5-final/validacion.json).

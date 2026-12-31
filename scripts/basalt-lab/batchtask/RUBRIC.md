# Batchtask v1 · criterios fijados antes de evaluar al modelo

Registrar por separado los aciertos y el tiempo total hasta cerrar una entrega.
Exigir todos los casos públicos y privados, ejecución correcta de las pruebas propias,
ausencia de cambios fuera del alcance y uso real de los tres auxiliares. Sin esos
requisitos la entrega queda incompleta independientemente de la nota de revisión.

El revisor recibe la especificación, el esquema, los ejemplos, los cuatro archivos
y tests/ sin autor, trazas, resultados, duración ni variante. Debe examinar el código
antes de consultar ninguna métrica. No se admiten ejemplos precalculados, accesos
externos ni dependencias ajenas al contrato. Una infracción impide aprobar.

## Revisión sobre diez puntos

Cada comprobación vale 0,5 puntos. Registrar las evidencias por archivo y función
y justificar deducciones sin revelar casos privados. No conceder puntos por tamaño.

| Área | Máximo | Comprobaciones |
|---|---:|---|
| Integración | 2 | Usa realmente winners.sql, usa el binario, usa el módulo TypeScript, procesa el lote con una sola invocación por auxiliar externo |
| Corrección | 2 | Valida tipos y límites, resuelve duplicados y conflictos, trata extremos y empates temporales, conserva precisión y orden exactos |
| Diseño | 2 | Interfaces estables, separación de responsabilidades, rutas de error claras, ausencia de lógica duplicada y código muerto |
| Recursos | 1 | Barrido O(N log N) o mejor sin reservar por rango, evita consultas y subprocesos por fila y libera recursos |
| Pruebas propias | 3 | Expectativas independientes, límites y errores, conflictos y reintentos, concurrencia, precisión y orden, integración reproducible con instrucciones |

Objetivo provisional de calidad de 9,5/10 y todos los requisitos funcionales.
Un segundo revisor debe resolver diferencias de más de medio punto antes de
comparar variantes. Medir intentos rechazados, tiempo de agente, controles públicos,
evaluación externa y duración total por separado. Publicar también los fallos.

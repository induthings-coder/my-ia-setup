# Batchtask 4J · Segunda revisión ciega y contraste en CPU

31 de diciembre de 2026. Se verificaron los once archivos del paquete anónimo contra el punto de control cerrado y la [rúbrica](../../batchtask/RUBRIC.md), sin enlaces simbólicos. Un subagente de Codex sin historial recibió únicamente la ruta anónima e instrucciones de lectura estática. El primer arranque agotó su cuota sin emitir informe. El reintento entregó el siguiente dictamen antes de conocer las métricas. El coordinador conocía el historial y realizó después las verificaciones dinámicas. Sin GPU ni acceso a producción.

## Dictamen independiente de Codex

**9,5/10 por lectura estática.** Cada criterio vale medio punto. Las referencias de línea corresponden a la entrega privada.

| Criterio | Puntos | Evidencia |
|---|---:|---|
| 1. Consulta SQL real | 0,5 | report.py 9–11, 106–113 y 149. select_winners ejecuta la consulta con parámetros. |
| 2. Binario real | 0,5 | report.py 116–129 y 157–183. Los resultados de run_sweep alimentan el informe. |
| 3. TypeScript real | 0,5 | report.py 132–141 y 202–207. run_summary determina las filas de salida. |
| 4. Una llamada por auxiliar externo | 0,5 | report.py 144–171 y 190–205. Ambas llamadas quedan fuera de los bucles. |
| 5. Tipos y límites | 0,5 | report.py 13–86 y 191. Claves, enteros estrictos, nombres, estados y cotas. |
| 6. Duplicados y conflictos | 0,5 | report.py 88–103. Comparación de tuplas completas antes del filtro temporal. |
| 7. Extremos temporales | 0,5 | report.py 157–160 y sweep.cpp 39–67. Recorte y agrupación de cambios simultáneos. |
| 8. Precisión y orden | 0,5 | winners.sql 15 y summary.ts 5–39. BigInt, resto, productos cruzados y desempate ASCII. |
| 9. Interfaces | 0,5 | winners.sql 7–15, sweep.cpp 12–37 y 67, summary.ts 1–3 y 32–42, report.py 190–207. |
| 10. Responsabilidades | 0,5 | report.py 42–144 y 190–207. Validación, procesos y montaje separados. |
| 11. Rutas de error | 0,5 | report.py 42–103, 121–141 y 195–205. Aislamiento de casos y propagación de fallos. sweep.cpp 16–34 comprueba lecturas. |
| 12. Duplicación y código muerto | 0 | winners.sql 4 y 9–14 repite la cota superior al recuperar el mismo evento por clave primaria. report.py 155 reordena claves ya ordenadas. La rama 192–193 cubre una raíz distinta de la matriz garantizada. Deducción única. |
| 13. Complejidad | 0,5 | sweep.cpp 27–65. O(N log N) de tiempo y O(N) de memoria. |
| 14. Recursos | 0,5 | report.py 106–141, 171 y 203. Inserción por lotes, cierre en finally y dos procesos síncronos. |
| 15. Expectativas independientes | 0,5 | tests/run.py 35–43, 63–75, 102–125, 161–211 y 451–473. Referencias y resultados manuales. |
| 16. Límites y errores | 0,5 | tests/run.py 232–248, 351–353 y 501–552. Hay pruebas de fronteras, tipos y aislamiento. |
| 17. Conflictos y reintentos | 0,5 | tests/run.py 215–260 y 475–499. Intentos desordenados, duplicados y conflictos. |
| 18. Concurrencia | 0,5 | tests/run.py 310–353 y 440–473. Adyacencia, anidamiento y solapamiento. |
| 19. Precisión y orden en pruebas | 0,5 | tests/run.py 262–274 y 356–436. Acarreo, empates y razones próximas. |
| 20. Integración reproducible | 0,5 | tests/README.md 3–15 y 32–66, tests/run.py 144–158 y 439–591. Instrucciones y semillas fijas. |

No se observaron ejemplos precalculados en la implementación, acceso externo o dependencias ajenas al contrato. La lectura estática no certifica el rendimiento, el aislamiento de la ejecución ni los resultados de las pruebas.

## Contraste posterior del coordinador

Se usaron copias temporales con el aislamiento de grade.isolated, g++ C++20 con -O2 y la entrega sin modificar salvo en la prueba de mutación. No se repitió el juez privado. [Resultados originales](batchtask-4j.json) con las cuatro etapas aceptadas y 437/437 casos privados.

- **Anidación.** En Python 3.14 el informe procesó un lote con dos casos válidos vacíos y uno central con un elemento inválido de events formado por 10 o 2000 listas anidadas alrededor de cero. Solo invalidó el central. La hipótesis de RecursionError no se reprodujo.
- **Volumen.** Diez casos con 20 000 tenants distintos por caso, un trabajo por tenant, un ganador de siete tokens en [0,1) y ventana [0,10). Se comprobaron todas las filas, campos y orden. 5,52 s de pared para el proceso aislado, sin medir pico de memoria.
- **Procesos.** Con una envoltura de observación sobre subprocess.run en una copia, tanto el lote vacío como dos casos válidos separados por null ejecutaron una vez sweep y una vez Node. La batería propia comprueba el resultado sin contar procesos.
- **Conflicto totalmente anterior a la ventana.** Dos registros de la misma clave, ambos en [1,3), con siete y ocho tokens y ventana [5,10), seguidos por un caso vacío. El original detectó el conflicto y conservó el caso vacío. Se modificó únicamente la copia de validate_case para ignorar conflictos si ambos finales eran menores o iguales a lo. La sonda detectó el defecto y las pruebas propias siguieron pasando. Esta mutación adicional no se suma a las campañas previas porque pueden solaparse.

## Interpretación conjunta

Claude Code registró **9,0/10** en el commit 593674e. Dedujo medio punto por límites y otro medio por conflictos fuera de ventana. Codex otorgó esos dos criterios por la cobertura existente y descontó medio punto por redundancia. La sonda confirma una laguna de cobertura, además de los límites máximos observados en 4J. No demuestra un error funcional en la entrega original.

La diferencia es de 0,5 puntos. La rúbrica exige resolver diferencias superiores a 0,5 antes de comparar variantes. Se conservan ambos dictámenes, sin promediarlos ni acumular sus deducciones. **No se acredita una calidad sostenida de 9,5/10.** Una única entrega y dos lecturas no permiten inferir consistencia entre ejecuciones.

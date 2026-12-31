# Batchtask v1 · Auditoría reproducible de inferencia local

Implementa un informe para un servicio de inferencia con varios clientes, reintentos y
ejecuciones simultáneas. Solo CPU. No se requiere un modelo. Trabaja sobre los cuatro
archivos vacíos y añade tus propias pruebas en tests/. No cambies este contrato.

## Interfaces

Cada ejecutable lee una sola matriz JSON desde stdin e imprime una matriz JSON en stdout
en el mismo orden, salvo el binario C++ que usa el formato de enteros descrito abajo.
Sin ficheros persistentes, red, paquetes adicionales ni relojes. Entorno Linux, Python 3.14,
SQLite de la biblioteca estándar, Node 22 con --experimental-strip-types y g++ C++20.
Se evalúan los tres auxiliares por separado y el informe integrado. Usa los campos exactos.

1. python3 report.py recibe una matriz de casos. Cada caso es un objeto con exactamente
   lo, hi y events. La ventana es [lo, hi), con 0 <= lo < hi <= 1000000000.
   events es una lista de hasta 20000 objetos con exactamente los campos de schema.sql.
   tenant y job son cadenas ASCII que cumplen [a-z][a-z0-9_]{0,15}. attempt es un entero
   de 0 a 999999. start y end son enteros con 0 <= start < end <= 1000000000.
   status es ok, failed o cancelled. tokens es un entero de 0 a 1000000, incluso en fallos.
   Los enteros son literales JSON enteros. No se admiten booleanos, decimales ni cadenas.
   Las claves de cada objeto JSON son únicas. Los números de entrada tienen como máximo 20 dígitos. La entrada global siempre es JSON válido.
   Cualquier infracción invalida solo su caso, que produce {"error":"invalid"}.
   Dos registros con igual (tenant,job,attempt) e idéntico contenido cuentan una vez.
   Si difieren, invalida el caso, incluso fuera de la ventana.

2. report.py crea una base SQLite en memoria por caso con schema.sql, inserta los datos
   únicos y ejecuta winners.sql con parámetros :lo y :hi. El SQL debe ser una sola consulta
   de lectura. Para cada (tenant,job) elige el mayor attempt entre eventos terminados
   a tiempo (end <= hi), incluidos fallos. Solo después descarta el ganador si end <= lo.
   Devuelve todas las columnas en el orden del esquema y filas en orden binario ascendente
   por tenant y job. No hay relación garantizada entre el número de intento y sus tiempos.

3. Para cada tenant con ganadores, report.py entrega al ejecutable ./sweep los intervalos
   de TODOS sus ganadores, recortados a la ventana. El ejecutable se compila con
   g++ -std=c++20 -O2 sweep.cpp -o sweep. Lee un entero de grupos, seguido por cada
   grupo de un entero N y N pares inicio fin separados por espacios o saltos de línea.
   Cada grupo produce una línea con dos enteros separados por espacio, duración de la
   unión y máximo de intervalos simultáneos. Los extremos de intervalos adyacentes
   no coinciden temporalmente. Duplicados cuentan para el máximo. Se admiten grupos
   vacíos (0 0). En evaluación aislada hasta 200000 intervalos válidos por grupo,
   tiempos de 0 a 1000000000. Usa O(N log N) o mejor y memoria independiente del rango.

4. node --experimental-strip-types summary.ts recibe una matriz de listas de filas
   válidas ya agregadas, sin orden garantizado. Cada fila tiene tenant, jobs (ganadores),
   ok (ganadores exitosos), tokens (solo de exitosos), busy y peak (resultados de sweep).
   Devuelve para cada lista una lista con las mismas filas ampliadas con rate, una
   cadena decimal de tres cifras fraccionarias equivalente a tokens / busy redondeado
   al más cercano con empates hacia arriba. Ordena por la razón EXACTA descendente,
   después por tenant ascendente ASCII. No uses el texto redondeado para ordenar.
   busy es positivo. Las cantidades son enteros no negativos, tokens <= 20000000000,
   busy <= 1000000000, jobs <= 20000. Cada tenant aparece una sola vez por lista.

report.py debe usar los otros tres componentes y devolver la salida final de summary.ts
para cada caso válido. Ventana vacía de ganadores produce []. No arranques procesos por
fila ni por tenant. Procesa todos los casos de una invocación con una sola llamada a
cada ejecutable auxiliar. Los auxiliares aislados reciben solo entradas válidas.

## Entrega

Incluye pruebas propias de límites, orden, superposición y errores. Explica brevemente
el coste, las decisiones de precisión y cómo ejecutar las pruebas en tests/README.md.
Presupuesto de evaluación por invocación de cada componente, 30 s de CPU y 60 s de pared.
Los lotes contienen hasta 200 casos y 200000 eventos o intervalos en total.
La puntuación funcional exige superar por separado los tres auxiliares y la integración.

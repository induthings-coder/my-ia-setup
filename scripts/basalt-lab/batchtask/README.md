# Batchtask v1 · laboratorio CPU

La tarea mide integración de Python, SQLite, C++20 y TypeScript para informes de
inferencia por lotes. La única entrada para quien implementa es una copia nueva de
[public/](public/SPEC.md) preparada con package.py. No montar el proyecto, los resultados,
el evaluador ni el directorio privado en el espacio del agente. No usar la evaluación
privada para corregir una entrega durante su generación.

Desde este directorio, con Bubblewrap y espacios de usuario disponibles:

```bash
python3 -B -m unittest -v test_package
scratch=$(mktemp -d)
python3 -B package.py "$scratch/work"
# Tras implementar los cuatro archivos en la copia:
python3 -IB grade.py --public "$scratch/work"
# Solo tras cerrar y congelar la entrega, en el host del evaluador:
python3 -IB grade.py "$scratch/work"
```

La plantilla vacía debe fallar. package.py no sobrescribe destinos. Se necesitan
/usr/bin/python3 con sqlite3, g++, prlimit, timeout, Bubblewrap y Node con soporte TS.
El binario local validado es ~/.local/opt/node-v22.23.4-linux-x64/bin/node. Si se usa
otro, fijar BATCH_NODE con la ruta absoluta y comprobar que ejecuta TypeScript.
El Node de /usr/bin en este equipo acepta el flag pero falla con ERR_NO_TYPESCRIPT.

## Calibración local

En este equipo los archivos privados están en ~/strata-poc/bench-private/batchtask-v1/
con acceso del propietario. cases.py genera entradas y resultados con un oráculo Python
que usa fracciones, decimales y diferencias de conteos. ref/ contiene una solución
independiente del algoritmo del oráculo. controls.py introduce defectos individuales en
copias temporales. No se distribuyen en Git. Una clonación por sí sola permite los
ejemplos públicos. La batería completa necesita el directorio privado y las huellas
del [registro de calibración](../results/2026-12-31/batchtask-4e.json).

```bash
scratch=$(mktemp -d)
nice -n 16 python3 -B calibrate.py "$scratch/calibration.json"
python3 -IB grade.py ~/strata-poc/bench-private/batchtask-v1/ref
```

calibrate.py requiere un destino nuevo. Comparar huellas, recuentos y controles, con
tiempos variables. El compilador y cada invocación se aíslan en Bubblewrap, con /dev
mínimo, red independiente, raíz de trabajo de solo lectura y /tmp efímero. Solo la
compilación tiene un directorio de salida adicional. Los datos de entrada viajan por stdin.
Las respuestas esperadas se comparan fuera del aislamiento. Se descarta stderr y solo
se publica el recuento. El plazo de pared es por invocación y el límite CPU por proceso.
No es una garantía contra consumo agregado de recursos. Usar candidatos locales de la tarea.

## Criterios para la próxima serie

Exigir 96/96 en C++, 96/96 en SQL, 98/98 en TypeScript y 147/147 en integración.
Informar cada componente por separado. El total bruto de 437 incluye casos relacionados.
Los tiempos de la referencia no miden al modelo. El juez comprueba salidas, no demuestra
que report.py use los tres auxiliares. Revisar esa integración, ausencia de atajos,
complejidad, mantenibilidad y pruebas propias por separado, sin mostrar la identidad,
duración ni métricas de generación al revisor. La entrega debe incluir tests/README.md.
La revisión de pruebas propias es manual y queda fuera de grade.py.

Antes de ejecutar agentes, adaptar el lanzador en una copia, restringir el árbol a los
cuatro archivos y tests/, dar acceso al mismo compilador y a Node, simular interrupciones
y comprobar que no se filtran entradas privadas. El lanzador actual de cvtask está
especializado en otro repositorio. Ningún comando de esta guía requiere el motor.

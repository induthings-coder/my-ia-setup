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

## 4F · lanzamiento por etapas

Desde este directorio, con Bubblewrap y permisos para espacios de usuario, solo CPU:

```bash
python3 -B -m unittest -v test_package test_launch
scratch=$(mktemp -d)
nice -n 16 python3 -B launch.py --simulate "$scratch/run"
cat "$scratch/run/attempts.ndjson"
```

El simulador habla con un servidor HTTP ficticio de loopback en puerto efímero. El 18080
que ve el proceso simulado está dentro de un espacio de red separado. No accede al motor.
El cliente simulado está hecho a medida de los ejemplos públicos y se descarta para medir
calidad. No entregar simulator.py al modelo. El comando requiere escoger un modo explícito.

El orden es SQL, C++20, TypeScript e integración Python. El supervisor entrega la copia
pública, tests/ y el trabajo aceptado previamente. El agente ve las herramientas, su
binario y el relé. El contrato, esquema y ejemplos son inmutables por comparación de bytes.
Se permite cambiar el archivo de la etapa y tests/. En integración se permiten los cuatro
archivos para corregir incompatibilidades. Los controles de cada etapa se repiten en las
posteriores. Los ejemplos de auxiliares se derivan de example.json. Los tests finales se
lanzan como python3 tests/run.py con ./sweep compilado y la copia de solo lectura.

El límite del agente es 900 s por intento, dos intentos por etapa. Se descartan los cambios
rechazados. Los controles tienen plazos propios. El registro solo guarda etapa, resultado,
tiempo del agente cuando concluye y tiempo total por intento. No incluye prompts, respuestas
ni trazas de las herramientas. Los rechazos no se reenvían al agente. Los sufijos de los
puntos de control son aleatorios. state.json se sustituye de forma atómica y conserva el
último árbol aceptado con sus huellas. Un bloqueo impide dos coordinadores simultáneos.
En caso de interrupción, usar el mismo comando con --resume y la misma carpeta.
Una entrega cerrada no admite reanudación. Los tiempos de comprobación se solapan con el
coste de copiar el árbol en la medida global. No comparar estos tiempos con cvtask.

### Separación de la evaluación

Para una futura ventana autorizada, el modo --authorised-lab-key requiere el archivo key
de un directorio con sufijo .window, privado del usuario. Solo apunta al laboratorio en
127.0.0.1:18080. Este lanzador no gestiona Docker, restauración, monitor de memoria ni
autorización. La ruta de Claude Code no se ha probado con un motor real. No ejecutar
ese modo sin ventana autorizada y supervisión externa. El comando anterior con --simulate
es suficiente para repetir las comprobaciones de CPU.

Para una entrega real cerrada, después de restaurar, ejecutar python3 -B finish.py RUTA_RUN.
Valida protocolo, secuencia y huellas, genera una copia y guarda evaluation.json una sola vez.
Nunca realimentar al agente con el resultado. grade.py se mantiene para referencias sin
gestionar y muestras públicas. Estos controles separan las etapas del flujo normal. No
constituyen autenticación frente al dueño local que pueda modificar el estado. No montar
el directorio de ejecuciones ni este repositorio en el agente.

Aplicar [la rúbrica fijada en 4F](RUBRIC.md) antes de comparar variantes. Revisar a mano
que tests/run.py sea sustantivo, que se usen los tres auxiliares y que no haya respuestas
precalculadas. Un código de salida cero en pruebas propias no demuestra estas condiciones.

## 4G · supervisión y congelación

Desde este directorio, con Bubblewrap y espacios de usuario disponibles, en el equipo de referencia:

```bash
python3 -B freeze.py
nice -n 16 python3 -B -m unittest -v test_package test_launch test_supervise
scratch=$(mktemp -d)
nice -n 16 python3 -B rehearse.py "$scratch/report.json"
```

[Informe de CPU](../results/2026-12-31/batchtask-4g.json). rehearse.py solo usa simulación.
Para practicar la recuperación manualmente, con una carpeta nueva:

```bash
scratch=$(mktemp -d)
python3 -B supervise.py "$scratch/window" --seconds 3 --stall sweep
# Se espera 124 al vencer el plazo. Examinar windows.ndjson antes de reanudar.
python3 -B supervise.py "$scratch/window" --resume
```

supervise.py arranca, detiene, vuelve a arrancar y verifica un servicio HTTP desechable.
Tras verificarlo al final lo elimina. Los puertos de host son efímeros y las claves
aleatorias. El supervisor solo invoca launch.py --simulate. No controla el servicio
real, Docker ni hardware. El plazo por invocación usa reloj monotónico y una alarma
en el hijo. Ante cancelación se pide terminación y se espera hasta 4 s antes de
forzar la salida del grupo del lanzador. La limpieza y verificación se contabilizan
por separado. Una nueva invocación con --resume recibe un presupuesto nuevo.
La ruta directa de launch.py admite --global-seconds, predeterminado 2700, además
del límite individual de 900 s. Estas reglas sustituyen lo indicado en 4F sobre el
plazo global. Ni el gestor de señales ni la limpieza garantizan recuperación ante
SIGKILL del propio supervisor o caída del sistema.

El supervisor muestrea el árbol en /proc cada 50 ms aproximadamente. La suma de RSS
puede contar páginas compartidas varias veces y pasar por alto picos o procesos breves.
child_cpu_s es el incremento de RUSAGE_CHILDREN comunicado al supervisor, no una
medición exhaustiva de los espacios de nombres. El agente emite stream-json. El lector
descarta el contenido, limita las líneas a 1 MiB y registra contadores numéricos,
éxito y eventos omitidos o malformados. Los tokens del simulador son sintéticos.
first_assistant_s mide el primer evento de asistente desde el inicio del cliente,
no el primer token del motor. El tiempo del agente incluye el preflight y el relé.
El informe anterior de 4F no contiene estas columnas.

Antes de cada intento, se exige loopback, /health listo con el modelo y contexto
previstos, rechazo sin clave y un único modelo cargado en /v1/models con clave.
Se usan conexiones directas sin proxy ni seguimiento de redirecciones. Son controles
de coherencia de la API. Para una ventana real verificar además imagen, contenedor,
montajes, reserva y propiedad del puerto en el supervisor de infraestructura.

[protocol-4g.json](protocol-4g.json) fija las huellas del protocolo, la calibración
4E y ejecutables locales. freeze.py --create solo crea un archivo nuevo. No regenerar
para eludir una discrepancia. Comparar cambios y separar la siguiente serie. La ruta
real de launch.py exige la coincidencia pública antes de conectar, sin leer los
ficheros privados. La verificación completa local y finish.py comprueban además las
huellas de la referencia y el juez privado. Un cambio de herramientas o del cliente
puede invalidar la serie. Mantener el entorno de la serie hasta cerrar la evaluación.
No se han medido inferencias ni se autoriza usar el modo de laboratorio real.

## 4H · Ensayo CPU del cliente y de la política de ventana

Desde este directorio, con los binarios y la calibración local de 4G disponibles, ejecutar en Linux con Bubblewrap y espacios de nombres habilitados.

```bash
python3 -B freeze.py
nice -n 16 python3 -B -m unittest test_package test_launch test_supervise test_infrastructure
nice -n 16 python3 -B client_rehearsal.py
```

El último comando exige el cliente congelado y solo usa la parte pública. Crea una copia desechable y una clave aleatoria por caso. El 18080 del proceso aislado conecta por el relé de 4G a un puerto efímero propio en loopback del host. El servidor sintético emite eventos SSE de Messages y solicita una escritura inocua en tests/probe.py. Comprueba contenido, confirmación tool_result, contadores y resultado final. En el segundo caso /health y /v1/models siguen sanos, pero Messages devuelve 401. El ensayo espera reintentos y cancelación a los ocho segundos con este cliente. Los recuentos pueden variar. El programa imprime solo agregados. No pasar claves, puertos ni rutas de producción.

[infrastructure.py](infrastructure.py) contiene la política sin adaptador de host. [test_infrastructure.py](test_infrastructure.py) inyecta observaciones y fallos en memoria. Las rutas con ~ representan fuentes normalizadas. Un adaptador futuro deberá resolverlas, validar fuentes reales, identidad y propiedad antes de actuar, garantizar exclusión mutua, tomar muestras cada segundo, acotar cada llamada, gestionar señales y comprobar el cierre del hijo. La limpieza por propietario debe ser idempotente incluso tras una creación parcial. Un fallo de recuperación invalida la ventana. Nunca calificar antes de verificar la restauración.

[Resultados agregados](../results/2026-12-31/batchtask-4h.json). Ambos ensayos son independientes. No hay un supervisor operativo para producción ni autorización de inferencia.

## 4I · Cliente supervisado y recuperación en CPU

Desde este directorio, con los mismos requisitos locales de 4H y sin argumentos adicionales, ejecutar lo siguiente.

```bash
python3 -B freeze.py
nice -n 16 python3 -B -m unittest test_package test_launch test_supervise test_infrastructure test_integrated
nice -n 16 python3 -B integrated.py
```

[El ensayo](integrated.py) usa un directorio temporal privado por escenario. Emite una línea JSON agregada por ventana. Exigir salida cero del conjunto, porque también verifica la secuencia de intentos tras la reanudación. El hijo usa el flujo simulado de launch.py con sustituciones en memoria del endpoint, agente y observador. Claude Code participa en una sonda previa a la implementación C++. La API sintética pide escribir un marcador o ejecutar sleep 30 en Bubblewrap. El simulador produce los archivos de las cuatro etapas y se aplican los controles públicos. No pasar claves, carpetas ni puertos. No evaluar estos archivos con finish.py.

La política de 4I corta al observar tres eventos api_retry consecutivos sin evento de asistente válido entre ellos. Los 401 se cuentan por separado en el servidor sintético. Se exige éxito tras un fallo transitorio. Se prueban SIGTERM al hijo, pérdida de salud inyectada y límite de cinco segundos mientras se observa la herramienta. Los demás escenarios disponen de 25 segundos por ventana. La verificación de huellas del hijo consume parte de ese tiempo. El muestreo de procesos Linux puede omitir procesos breves.

[observations.py](observations.py) recibe datos ficticios de un contenedor en ejecución, con rutas normalizadas y propietarios de puertos aportados por el llamador. El bloqueo flock protege solo a participantes que utilicen el mismo archivo. Aquí se limita al directorio del ensayo. [test_integrated.py](test_integrated.py) incluye una prueba separada de recuperación del servidor HTTP temporal por el padre tras la salida abrupta del controlador. No hay acceso a Docker, servicios del sistema ni GPU. Ver [resultados](../results/2026-12-31/batchtask-4i.json).

## 4J · Resiliencia y referencia real

Para reproducir **solo las pruebas en CPU** desde este directorio, sin acceso a Docker ni servicios, ejecutar

```bash
python3 -B freeze.py
nice -n 16 python3 -B -m unittest test_package test_launch test_supervise test_infrastructure test_integrated test_reference
nice -n 16 python3 -B resilience.py
```

[resilience.py](resilience.py) separa la propiedad del hijo y el bloqueo de la ejecución del controlador. Cuando desaparece el controlador con una herramienta activa, el padre cancela el hijo, verifica los relés y el punto de control y restaura el servidor HTTP temporal. La calibración compara dos y tres rechazos transitorios, un control con tres rechazos sin límite por racha y una demora de cuatro segundos. El tercer rechazo puede preceder a una recuperación válida. No aplicar el corte de 4I al lanzamiento real.

### Ventana de referencia

[reference_window.py](reference_window.py) actúa sobre servicios reales. Usar únicamente con autorización explícita nueva y una ventana exclusiva por ejecución. El modo --check consulta Docker, systemd y los endpoints de salud y modelos sin generar texto. Verifica las huellas, reserva, contexto, montajes, puertos y ausencia de clientes. Confirmar previamente el permiso de la unidad de usuario para parar y arrancar mistral.service y que el equipo esté disponible. La exclusión depende del bloqueo y de no iniciar otras cargas durante la ventana.

La invocación siguiente documenta el procedimiento de 4J. Ejecutarla desde batchtask solo con autorización. No reutilizar el identificador de otra ventana.

```bash
dir="$PWD"
name="$(date +%Y%m%d-%H%M%S)-$(python3 -c 'import secrets;print(secrets.token_hex(4))').window"
systemd-run --user --unit="basalt-4j-${name%.window}" --working-directory="$dir" \
  --property=RuntimeMaxSec=2720 --property=TimeoutStopSec=360 \
  --property="ExecStopPost=/usr/bin/python3 -B $dir/reference_window.py --recover $name" \
  /usr/bin/python3 -B "$dir/reference_window.py" --authorised-window "$name"
```

El reloj de 2700 s comienza antes de parar producción. Se presupuestan aparte cancelación y restauración. El límite de la unidad es un respaldo. Vigilar la unidad y consultar solo contadores agregados. Si es necesario cancelar, parar la unidad transitoria con systemctl --user stop. Su salida normal y ExecStopPost intentan la recuperación. Si falla, comprobar primero la identidad del laboratorio mediante su etiqueta batchtask.window, la disponibilidad de memoria y el estado del servicio. No borrar por nombre. El modo --recover con el mismo identificador reintenta la recuperación de una ventana armada sin restauración verificada. No abrir otra ventana. La recuperación no cubre la pérdida del sistema ni del gestor de usuario.

Los archivos locales quedan en ~/basalt-batchtask-runs/$name con permisos privados. Antes de evaluar, comprobar restauración verificada, misma identidad, ausencia del laboratorio y cierre completo. Solo entonces ejecutar finish.py sobre el subdirectorio run una vez y scorecard.py sobre la ventana. Si quedó incompleta, omitir finish.py. Mantener fuera del repositorio entregas, intentos originales y archivos de control. El cálculo de generación suma tokens y divide por la suma de tiempos estimados a partir de las tasas redondeadas del motor. El tiempo de pared de intentos excluye la carga y la restauración.

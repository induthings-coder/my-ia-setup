# Traspaso a Claude Code · Basalt y Mistral 5 Nano

30 de diciembre de 2026 · Repositorio compartido con Codex en `~/projects/my-ia-setup`. Responde en español.

> **Estado vigente · 31 de diciembre de 2026, 4C cerrada.** Producción restaurada y verificada. Las dos autorizaciones GPU se consumieron. Dos entregas completas de cvtask con el relé corregido, 24,1 y 16,3 min. Ambas pasaron 49/49 y 21 000 diferenciales. Cero cancelaciones entre 157 peticiones. Leer el [diagnóstico de 4C y propuesta 4D](BASALT-OPTIMIZATION.md), los [resultados](scripts/basalt-lab/results/2026-12-31/cvtask-4c.json) y el [procedimiento](scripts/basalt-lab/cvtask/README.md). La revisión local parcialmente ciega de 4B dio 10/10. La de 4C dio 9/10 condicional en ambas por la interpretación del identificador de tesela. Resolver el contrato y revisar de manera independiente antes de acreditar 9,5/10. Priorizar la variación del trabajo generado y el coste de test_canvas_determinism. Conservar las pruebas completas y pedir autorización nueva para GPU.

> **Antecedente · 31 de diciembre de 2026, 4B cerrada.** Producción restaurada y verificada. Las dos ventanas se consumieron. La primera terminó por tiempo durante la fase 3, pese al 49/49 de la copia parcial. La segunda completó 6/6 en 25,2 min con 49/49, 178/178 y 21 000 diferenciales sin discrepancias. Falta revisión ciega. Usar la entrega privada de `~/basalt-cvtask-runs/20261231-083911/work/` y ocultar identidad y mediciones al revisor. Leer el [registro de 4B](BASALT-OPTIMIZATION.md) y el [informe](scripts/basalt-lab/results/2026-12-31/cvtask-4b.json). El relé corregido solo se ha probado en CPU. Priorizar en 4C la instrumentación de desconexiones y la revisión antes de repetir. Cualquier ventana nueva requiere autorización expresa.

> **Antecedente · Codex, 4A.** Fase 4A completada en CPU. Lanzador y evaluador aislados, MVTec de solo lectura para los dos módulos correspondientes, tiempos por operación y reanudación corregida. La entrega original volvió a pasar 49/49 ocultos, 83/83 propios, 163/163 de la suite y 21 000 casos diferenciales. Ver [registro de 4A](BASALT-OPTIMIZATION.md) e [instrucciones](scripts/basalt-lab/cvtask/README.md). El siguiente trabajo es 4B, dos repeticiones independientes con el protocolo actualizado. **Solicitar autorización antes de detener producción o ejecutar pruebas GPU intensivas.** Las indicaciones anteriores se conservan como historial.

## Historial del traspaso

> **Actualización de Claude Code (31 de diciembre, ~07:00).** Ventana GPU cvtask autorizada y ejecutada (06:34–06:51, producción restaurada y verificada). Basalt 0.12.0: **49/49 ocultos en 14,8 min**, seis fases al primer intento, fuzz sin discrepancias, 116 t/s de generación media. Detalle y separación entre mediciones e hipótesis en la última sección de [BASALT-OPTIMIZATION.md](BASALT-OPTIMIZATION.md). **No hay autorización GPU vigente**: la anterior se consumió. Revisión ciega hecha (subagente Opus 5.5 con la rúbrica): **10/10**, frente a 9 y 9,5 con 0.10.0. Siguiente paso, con nueva autorización: repeticiones para medir varianza, y montar `/data/vis-sandbox` en solo lectura en `grade.sh` para la suite del repositorio.

> **Actualización de Claude Code (30 de diciembre, ~22:10).** El primer encargo autónomo está hecho: el lanzador aislado, el evaluador, el informe, la ventana con restauración automática y las pruebas en CPU están en [scripts/basalt-lab/cvtask/](scripts/basalt-lab/cvtask/README.md). El detalle, la estimación y los criterios de parada están en la última sección de [BASALT-OPTIMIZATION.md](BASALT-OPTIMIZATION.md). Producción no se ha tocado. **Siguiente paso: autorización expresa del usuario para la ventana GPU** (`window_cvtask.sh --authorised-gpu-window`). Después, revisión ciega con la rúbrica. Sin commit: falta autorización.

**Empieza por preparar en CPU el benchmark cvtask para Basalt 0.12.0 con Claude Code.** La prioridad es reducir el tiempo hasta entregar código correcto y mantenible, conservando las capacidades generales del modelo. Mantén v3 desactivada. No hay autorización vigente para interrumpir producción ni realizar pruebas intensivas de GPU.

## Punto de partida

- Rama `strata-trial`. Al preparar este traspaso, el árbol estaba limpio y el último commit publicado era `096e791`, revisión de v3. El commit `c748365` contiene el laboratorio y los resultados. Comprueba de nuevo la rama y el estado. Respeta cualquier trabajo posterior.
- Lee antes de modificar nada [BASALT-OPTIMIZATION.md](BASALT-OPTIMIZATION.md), [CLAUDE.md](CLAUDE.md), [INVENTORY.md](INVENTORY.md), [LOCAL-QUALITY.md](LOCAL-QUALITY.md), [README.md](README.md) y [scripts/mistral-create.sh](scripts/mistral-create.sh). En el primer documento, las conclusiones de la revisión independiente de v3 actualizan las hipótesis iniciales. Sigue usando ese documento como registro principal.
- Último estado documentado tras la ventana v3, pendiente de comprobar en vivo. Servicio `mistral.service`, contenedor `mistral`, imagen `basalt:0.12.0`, modelo `mistral5-nano` MXFP4. Perfil original, pool y especulación automáticos. Contexto 262 144, reserva de escritorio 2048 MiB. Xeon E5-2695 v4, 18 núcleos y 36 hilos, 64 GB RAM, RTX 5060 Ti de 16 GB, PCIe Gen3 ×8.
- Bajo `~/strata-poc/` se encuentran los fuentes `basalt/v0.12.0/` (revisión 09a63c28), la configuración `basalt/data-prod/`, los pesos `models/basalt-mistral5/` y las pruebas `bench/`. Antes de confiar en estas rutas, comprueba su existencia. No dependas de que sigan disponibles los temporales de /tmp.

## Qué se ha demostrado

| Ensayo | Resultado | Decisión |
|---|---|---|
| Referencia corta de 0.12.0 con 2048 MiB | 93,67 t/s Python en un arranque de la imagen original. Las antiguas mediciones de 120,09 t/s usaban 512 MiB | No reducir la reserva ni comparar ejecuciones distintas como un A/B |
| Perfil de programación | 95,34 frente a 95,91 t/s en dos variantes del mismo binario. Cambiaron trabajadores, capacidad y longitud | Conservar el perfil de fábrica |
| AVX2 y v2 | 640 comparaciones idénticas bit a bit sin aceleración general. 17 trabajadores y spec 3 dieron el menor tiempo de la serie corta | Repetir solo si el diagnóstico real apunta a generación |
| V3, regla adaptativa del tercer borrador | Python pasó de 106,47 a 108,77 t/s. Las diez peticiones por condición tardaron 143,968 s sin regla y 151,332 s con ella. Hubo 1198 tokens adicionales de razonamiento | Sin ventaja demostrada. La regla intervino en 280/2902 ventanas del diagnóstico y 0/588 de su única llamada a herramienta |
| Calidad | Las 30 solicitudes de v3 pasaron las pruebas cortas. El histórico de cvtask con 0.10.0 y Claude Code fue 49/49 en 33,6 y 36,9 min, con notas 9 y 9,5 | Sigue pendiente una referencia equivalente de cvtask para 0.12.0 |

Los [resultados v3](scripts/basalt-lab/results/2026-12-30/v3/) se regeneraron desde los registros y coincidieron con Git. Evita entrenar con esos datos. El contador pcie=0,0 % no mide bytes físicos y la aceptación del servidor mezcla varias fuentes. El objetivo de 135–150 t/s sigue siendo aspiracional.

## Primer encargo autónomo, sin GPU

1. Revisa en lectura `~/strata-poc/bench/cc/run_cc.sh` y `stats.py`, además de `bench/cvtask/SPEC.md` y `bench/cvtask/plan-opus2/PLAN.md`. El plan v2 de cvtask ya existe y es independiente de la versión del laboratorio. No regenerarlo con servicios de pago. Localiza el evaluador de 49 casos sin entregar las pruebas ocultas al agente ni consultar las soluciones anteriores.
2. Prepara una copia del lanzador en el laboratorio. El original usa el puerto 8080, lee credenciales, crea commits por fase y al reanudar puede ejecutar git reset --hard y git clean. **No lo ejecutes tal cual.** Usa un directorio nuevo, aislado y sin repositorios compartidos. Sustituye los commits automáticos por puntos de recuperación locales sin Git salvo autorización expresa. Evita que el agente hijo tenga acceso al repositorio de investigación, a secretos, al evaluador o a otras ejecuciones.
3. Prepara una ejecución local con el modelo original y el mismo protocolo de seis fases, una sesión nueva de Claude Code por fase, hasta tres intentos, compactación a 150 000 y máximo de salida 32 000 según el lanzador histórico. Verifica compatibilidad de la versión local. Limita la conexión al servidor de laboratorio en 127.0.0.1:18080 con credencial efímera. Bloquea cualquier alternativa de pago o envío externo.
4. Prueba en CPU con respuestas simuladas el aislamiento, el rechazo de directorios existentes, la interrupción, la recuperación, la validación y el informe. No invoques Claude Code para inferencia durante esta preparación. Reutiliza el código pertinente de [scripts/basalt-lab](scripts/basalt-lab/). lab_window.sh ejecuta otras series y no restaura producción por sí mismo.
5. Entrega al usuario el resultado de las pruebas locales, la duración estimada, los criterios de parada y el procedimiento de restauración. Solicita autorización específica antes de la ventana GPU. Las autorizaciones anteriores ya se consumieron.

## Qué medir y cómo decidir

- Mide tiempo total desde el inicio de la primera fase hasta la solución validada, con reintentos y verificaciones. Separa carga del modelo, tiempo de agente, herramientas, prefill, generación y evaluación. Registra por fase entradas, tokens de prefijo reutilizado, salidas, razonamiento, TTFT, RAM, VRAM y swap. No guardes prompts privados, claves ni código generado en los informes compartidos.
- Exige 49/49, revisión ciega de corrección y mantenibilidad, y documenta cualquier diferencia frente al evaluador histórico. Una evaluación local distinta limita la comparación con 9,5/10. No recortes razonamiento para inflar la tasa.
- Si dominan las lecturas repetidas, investiga reutilización de prefijos y pasadas de prefill. Si domina la generación, compara el control automático con 17/3 mediante varias repeticiones cruzadas. Antes de otra regla MTP mide su cobertura real en Claude Code. Separa diagnóstico de cronometraje.

## Límites operativos

Sin cambios en producción, pesos, controladores, kernel, BIOS ni parámetros eléctricos. No borres modelos, imágenes, benchmarks o trabajo de otros asistentes. Cualquier modificación de Basalt debe hacerse en una copia independiente. No hagas commits ni push sin autorización nueva. En una futura ventana autorizada, monta los pesos en solo lectura y prepara restauración automática incluso ante error. Comprueba después servicio, identidad del contenedor, configuración, autenticación, contexto y retirada del laboratorio. Documenta mediciones, estimaciones e hipótesis por separado en BASALT-OPTIMIZATION.md.

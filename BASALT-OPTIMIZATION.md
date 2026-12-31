# Optimización de Basalt para programación local

## Estado vigente · 31 de diciembre de 2026

**Plan cerrado.** Conservar Basalt 0.12.0 original con los ajustes automáticos. Las fases 4A a 4E del plan original están hechas y el usuario descartó las fases 5 y 6. Ver el [cierre definitivo](#cierre-definitivo-del-plan--31-de-diciembre-de-2026) al final, que sustituye al acta anterior.

### Resultados consolidados

| Tarea en Basalt 0.12.0 | Pruebas ocultas | Generación ponderada | Calidad revisada |
|---|---:|---:|---|
| [cvtask, serie 4D](scripts/basalt-lab/results/2026-12-31/cvtask-4d.json) | 49/49 en las cuatro | 116,63 t/s | 6,5–8/10 tras el contraste de 4G |
| [Batchtask](scripts/basalt-lab/results/2026-12-31/batchtask-4j.json) | 437/437 | 104,65 t/s | [9 y 9,5/10](scripts/basalt-lab/results/2026-12-31/revision-batchtask-4j.md), dos revisiones |
| [long24, fase 4D original](scripts/basalt-lab/results/2026-12-31/long24-4d.json) | 64/65 | 113,86 t/s | 7,25/10 con la rúbrica común |

Cada tarea tiene su propia rúbrica. Las dos notas de Batchtask corresponden a una misma entrega. El revisor de Codex hizo lectura estática. En long24 se compararon dos entregas con un solo revisor. Estas muestras no acreditan calidad sostenida ni permiten atribuir al motor toda la reducción de tiempo.

**Dictamen 4J. No se alcanza el objetivo conjunto.** Batchtask real superó 437/437 casos con 104,65 tokens/s en 18 min 31 s de intentos. En cvtask 4D las cuatro entregas pasaron 49/49 con 116,63 tokens/s ponderados y 6,5–8/10 tras revisión. Conservar Basalt 0.12.0 original. Producción restaurada y verificada. La autorización de una ventana queda consumida. Ver [agregados](scripts/basalt-lab/results/2026-12-31/batchtask-4j.json) y dictamen al final.

## Historial de 4I

**4I en CPU.** 38/38 pruebas y dos series completas de cinco ventanas sintéticas. Se interrumpió el cliente tras tres reintentos y se reanudó desde SQL con un fallo transitorio. [Resultados](scripts/basalt-lab/results/2026-12-31/batchtask-4i.json) y cierre al final. No hay evaluación de Mistral en Batchtask ni autorización GPU vigente.

## Historial de 4H

**4H en CPU.** 31/31 pruebas. Claude Code 2.1.358 completó una escritura con respuestas sintéticas. Ante un 401 persistente reintentó hasta agotar el plazo. El supervisor solo dispone de infraestructura simulada. [Resultados](scripts/basalt-lab/results/2026-12-31/batchtask-4h.json) y cierre de 4H al final. Sin mediciones de Mistral en Batchtask ni autorización GPU vigente.

## Historial de 4G

**4G en CPU.** La revisión ciega independiente de 4D y las sondas posteriores corrigen el 10/10 provisional de 4E. Con la lectura estricta de la rúbrica, las cuatro entregas obtienen entre 6,5 y 8/10 pese al 49/49 original. Supervisión simulada de Batchtask verificada, 17/17 pruebas y protocolo congelado. Sin uso de GPU ni cambios en producción. Ver [acta](scripts/basalt-lab/results/2026-12-31/revision-ciega-4g.md), [ensayo](scripts/basalt-lab/results/2026-12-31/batchtask-4g.json) y diagnóstico final de 4G. Sin autorización GPU vigente.

## Historial de 4F

**4F en CPU.** Lanzador de Batchtask verificado con un agente simulado, ocho pruebas aprobadas y calibración de la referencia de 4E reproducida. Sin uso de la GPU ni cambios en producción. [Registro del simulador](scripts/basalt-lab/results/2026-12-31/batchtask-4f.json) e [instrucciones](scripts/basalt-lab/batchtask/README.md). Pendientes la revisión independiente de 4D y la medición del modelo real. Ver 4F al final.

## Historial de 4E

**4E en CPU.** Revisión local de las cuatro entregas de 4D, ensayo de validación concurrente y [Batchtask v1](scripts/basalt-lab/batchtask/README.md) calibrado con una referencia CPU. La batería privada tiene 437 casos. El modelo aún no ha ejecutado esta tarea. Ver el registro de 4E al final. No hubo ventanas GPU ni intervenciones en producción.

## Historial de 4C

**4C cerrada.** Dos entregas en 24,1 y 16,3 min con 49/49 ocultos en cada una. Cero cancelaciones en 157 peticiones. Queda una ambigüedad sobre identificadores negativos. Ver [informe de 4C](scripts/basalt-lab/results/2026-12-31/cvtask-4c.json) y el diagnóstico al final de este documento. Producción restaurada. Sin autorización GPU vigente.

## Historial de 4B

**4B cerrada.** Dos ventanas consumidas y producción restaurada. Una entrega completa en 25,2 min, 49/49 ocultos y 178/178 de la suite. La otra se interrumpió por tiempo. Corrección del relé validada en CPU después de medir. Ver [resultados y siguiente fase](#fase-4b--dos-ventanas-de-cvtask--31-de-diciembre-de-2026). Ninguna autorización GPU pendiente.

## Estado al cierre del 30 de diciembre de 2026

**Producción sigue en Basalt 0.12.0 con contexto de 262 144 tokens y reserva de 2048 MiB para el escritorio.** El script [mistral-create.sh](scripts/mistral-create.sh) escribe la reserva al crear el contenedor. Se puede ajustar mediante `VRAM_RESERVE_MIB`. El motor gestiona el perfil de expertos, el número de hilos y la especulación. Ninguna variante del laboratorio se desplegó.

Se completaron tres ventanas de GPU. El perfil especializado, la matriz de hilos y la reducción adaptativa de borradores no demostraron una mejora reproducible del tiempo hasta obtener código correcto. En v3 la tasa media de Python subió un 2,2 % y el tiempo total aumentó un 5,1 %. No se alcanzó el objetivo de 135–150 tokens/s. Los [resultados](scripts/basalt-lab/results/2026-12-30/) incluyen métricas por solicitud, sin las respuestas del modelo.

Las secciones siguientes conservan el orden histórico. Las autorizaciones se agotaron al cerrar cada ventana. Para otra prueba, priorizar tareas independientes, mantener la misma capacidad por capa y comparar tiempos hasta una solución validada.

## Auditoría inicial · 30 de diciembre de 2026

**Decisión provisional.** Mantener la configuración actual. Primero medir el tiempo de entrega de código correcto con la reserva de escritorio. Basalt ya prioriza expertos y ajusta su residencia durante la generación. La pregunta es cuánto mejora un perfil de programación tanto al arrancar como tras varias peticiones.

Alcance de esta revisión: lectura del código, configuración, cabecera del perfil y métricas existentes. Sin llamadas de inferencia, compilaciones, reinicios ni cambios en producción. No se ha medido todavía una variante especializada.

## Entorno y referencias

- Servidor con Xeon E5-2695 v4, 64 GB RAM y RTX 5060 Ti de 16 GB compartida con el escritorio, PCIe 3.0 x8.
- Contenedor activo `mistral`, imagen `basalt:0.12.0`. Mistral 5 Nano MXFP4 con alias `mistral5-nano`. Ver [inventario](INVENTORY.md), [configuración del equipo](CLAUDE.md) y [creación del contenedor](scripts/mistral-create.sh).
- Configuración leída en `~/strata-poc/basalt/data-prod/basalt_config.json`. GPU 0, contexto 262 144, `fit-max-tokens=true`, `vram-reserve-mib=2048`. Conservar esta reserva porque el navegador perdió fluidez con menos margen. Sin perfil ni ventana especulativa explícitos.
- Árbol local auditado en `~/strata-poc/basalt/v0.12.0`, etiqueta [v0.12.0](https://github.com/jesdga95/basalt/tree/09a63c28966a905ba28752d74fd99a7ce970c961). Las rutas de código siguientes parten de ese directorio. Se verificó la etiqueta de la imagen activa, sin cotejar su binario con una recompilación.

## Qué demuestran las mediciones disponibles

| Fuente | Observación | Límite |
|---|---|---|
| Prueba aislada 0.12.0 con reserva predeterminada de 512 MiB | 120,09 tokens/s de media en tres respuestas Python. Las tres y una llamada a herramienta pasaron los mismos 501 casos | Una sola función. La tasa incluye razonamiento. No representa una sesión completa de Claude Code |
| Misma prueba, entrada larga | Primer token a los 34,9 s con 152 110 tokens | Una operación aritmética tras texto de relleno mide latencia, no comprensión del repositorio |
| [Registro de producción](CLAUDE.md), reserva de 2048 MiB aplicada al arrancar | 115 tokens/s en una medición | Entradas distintas. No se puede atribuir a la reserva la diferencia frente a 120,09 |
| [cvtask histórico](LOCAL-QUALITY.md), 0.10.0 con Claude Code y plan v2 | 49/49 en 33,6 y 36,9 min, valoración 9 y 9,5 | Referencia histórica. Falta repetir con 0.12.0 y la reserva actual |

En el registro temporal de la comparación anterior, las tres respuestas Python mostraron aciertos del 63,0 al 65,4 %, aceptación de borradores del 62 al 66 % y `pcie=0.0%`. En cuatro respuestas recientes del servicio con salida, los aciertos fueron del 50,0 al 58,1 % y el indicador PCIe también marcó 0,0 %. Las peticiones de producción no están clasificadas por tarea. No se comparan como grupos equivalentes.

## Recorrido del código

### 1. Perfil al arrancar

- `src/models/mistral5/adapter.cpp:32-37` documenta el perfil mixto incluido, creado con 28 entradas de conversación, código y prosa, 512 tokens por entrada con selección voraz. `src/program/generate/adapter.cpp:394-405` resuelve el perfil y `src/models/mistral5/model.cpp:693-705` lo entrega al gestor de expertos.
- La cabecera de `data/profiles/mistral5-72x512.prof` contiene cinco enteros de 32 bits. Se leyó versión 1, 29 bloques, 512 expertos por bloque, 14 848 posiciones y 14 848 pares ordenados. Los 29 bloques incluyen 28 MoE y uno de predicción de varios tokens (MTP). El 72 del nombre no es la dimensión que debe usar un generador de perfiles. Ver `src/core/expert_cache.cpp:38-86`.
- El parámetro `expert-profile` permite probar otro orden inicial sin tocar los pesos. El esquema `docs/configuration/basalt_config.schema.json:147,238-239` limita el guardado automático a otras familias. El cargador de Mistral no activa el conteo persistente de `src/core/expert_tier.cpp:572`. No confiar en `expert-profile-save` para crear el perfil de Mistral en esta versión.

### 2. Adaptación durante la generación

- `src/models/mistral5/pack.hpp:104-110` y `model.cpp:693-706` de la misma carpeta fijan pesos de capacidad por bloque y parámetros de admisión y sustitución. Valores actuales: `kAdmitUses=2`, `kClaimsPerRow=128`, `kVictimHalfLife=256` y `kAdmitMargin=2`. No son cuatro opciones del servidor.
- `src/models/mistral5/experts.cpp:368-415` agrupa identificadores únicos por capa y ventana, consulta residencia, cuenta copias temporales, promueve si procede y actualiza las marcas de uso. Ver también `src/core/expert_tier_lookup.cpp:188-258` y `src/core/expert_tier_promo_stage.cpp:151`. Contar consultas únicas sobre esta ruta no equivale a contar activaciones por token.
- La caché KV y las copias de expertos comparten espacio. Una entrada larga puede desplazar copias. Separar lectura inicial y generación, e incluir sesiones largas. Ver `docs/models/mistral5.md:162-181`.

### 3. Qué significan los contadores

En una GPU, `src/models/mistral5/session_decode.cpp:239-246` añade los aciertos de copias temporales. Según `include/basalt/core/expert_tier.hpp:355-361` y `serve/service_finish.py:108-113`, el servidor calcula:

- `hit = hits / lookups`. El denominador incluye consultas atendidas por CPU. Un fallo de caché no implica copiar el experto entero a la GPU.
- `pcie = offloaded / (lookups + offloaded)`. Cuenta rutas clasificadas como transferidas, no bytes ni tiempo de espera del bus. El 0,0 % mostrado no excluye otras transferencias, promociones ni tráfico al leer la entrada.

**No se ha demostrado saturación PCIe.** Antes de modificar CUDA, correlacionar el tráfico real en ambos sentidos, la actividad de CPU, la aceptación MTP y los tiempos por fase. Separar la instrumentación de las mediciones cronometradas, como indica `docs/configuration/diagnostics.md:58`.

## Próximos experimentos, por orden

1. **Referencia reproducible.** En un contenedor de prueba con datos independientes, mismos pesos de solo lectura y reserva de 2048 MiB desde el arranque, repetir el plan v2 de cvtask con Claude Code. Registrar tiempo hasta superar las pruebas, reintentos, herramientas inválidas, pruebas ocultas y revisión de calidad. La GPU es compartida. Programar la prueba por separado sin competir con producción.
2. **Primero configuración.** Comparar `spec=4` (predeterminado, tres borradores), 3, 2 y 0 (sin MTP) según `docs/models/mistral5.md:286-295`. Usar las mismas entradas y límites, alternar el orden, separar arranque y caché caliente y repetir al menos tres veces. Registrar mediana y rango de tiempo al primer token, tiempo total, tokens generados, aceptación, aciertos, RAM, VRAM y swap. Probar contextos cortos y de 30K, 60K y 150K. Al desactivar MTP cambia también el espacio disponible.
3. **Perfil de programación.** Si hay margen, recoger en una compilación aislada histogramas por capa y experto antes de deduplicar, distinguiendo filas aceptadas, borradores y fase de lectura. Comprobar cobertura del bloque MTP y rutas que omiten la consulta. No registrar texto, código ni claves. Comparar el orden aprendido con el de fábrica en repositorios distintos de los usados para construirlo. Mantener la misma política adaptativa y la misma ventana MTP en ambos grupos.
4. **Criterio de adopción.** Exigir calidad igual o superior, 49/49 en cvtask y tiempo de entrega igual o menor frente a la referencia actual. Confirmar con una tarea real y revisión de mantenibilidad. Descartar mejoras de tokens/s que introduzcan regresiones o afecten al escritorio. No promover una variante por una sola ejecución.

### Cobertura solicitada

- Python para IA generativa y visión artificial, con preparación de datos, inferencia, pruebas de formas y precisión numérica.
- C, C++ y CUDA con verificaciones de límites, memoria y comparación frente a una implementación de referencia.
- Next.js, JavaScript, HTML5 y CSS con componentes, accesibilidad y comprobaciones de interfaz.
- Bash, PowerShell y SQL con casos de error, idempotencia y datos de prueba aislados.

Cruzar esos grupos con lectura de repositorios, depuración, edición de varios archivos y llamadas a herramientas. No se han fijado porcentajes por lenguaje. El primer objetivo es determinar si una única distribución especializada supera al perfil mixto. La poda y el entrenamiento de LoRA quedan fuera de esta fase.

## Segunda auditoría · 30 de diciembre de 2026

**Decisión.** Medir primero verificación especulativa y prefill. Mantener el perfil de programación como experimento único. Un perfil cambia dónde se ejecuta el cálculo, sin enseñar programación al modelo. Incluso con los mismos pesos, una ruta numérica distinta o borradores distintos pueden cambiar la salida.

### Estado y referencia pasiva con reserva de 2048 MiB

Comprobados con inspect, systemctl, nvidia-smi y lectura selectiva del JSON. Servicio activo, contenedor en ejecución desde 12:05:13 UTC, ID de imagen coincidente con la etiqueta (prefijo cc419d65d934), /models de solo lectura, pack de 59 214 119 810 bytes. GPU 16 311 MiB, libres 3080 MiB en una instantánea. Configuración de disco coincidente con la auditoría inicial. No se comprobó el hash de los pesos ni se auditó el binario. El árbol de Basalt está en 09a63c28 con Dockerfile.test sin seguimiento. En este proyecto ya estaban modificados CLAUDE.md y scripts/mistral-create.sh y sin seguimiento este documento. Solo se ha ampliado el documento y añadido scripts/basalt-lab.

Registros desde ese arranque, dos respuestas con todos los campos y otra sin generación. Sin peticiones nuevas ni lectura del contenido de conversaciones para clasificar la tarea.

| Entrada / reutilizados | Salida | t/s publicados | TTFT s | Aceptación | Hit | PCIe lógico |
|---|---:|---:|---:|---:|---:|---:|
| 22 / 0 | 39 | 40,5 | 0,3 | 49 % | 58,1 % | 0,0 % |
| 32 / 0 | 653 | 114,7 | 0,2 | 75 % | 53,0 % | 0,0 % |

La salida más rápida tuvo menor hit. Dos tamaños y aceptaciones distintos impiden inferir causalidad. No mezclar los totales persistentes entre arranques. Falta la referencia controlada de programación. Desde 114,7 hasta 135–150 se necesitaría reducir el tiempo por token un 15–24 % a longitud fija, cálculo orientativo sin predecir la mejora.

### Evidencias adicionales de la revisión 09a63c28

Rutas relativas al código de Basalt. Las condiciones descritas son ramas del código, no una traza de ejecución de esta GPU.

- **Residencia.** src/core/expert_tier_ram.cpp:663–707, load_rank, base_counts_for y ext_counts_for. Se conserva el orden por capa. Intercalar las mismas listas de otra forma es un control negativo. La cifra de slots del fichero no fija la capacidad efectiva. El plan puede mantener bases uniformes y repartir copias elásticas ponderadas solo si la geometría y los lugares permanentes lo permiten. include/basalt/core/tier_policy.hpp:93–105 distingue RAM libre, capacidad, copias, ubicaciones principales y fichero. src/models/mistral5/model.cpp:690–707 aplica pesos de pack.hpp:104–110 (1,9 para MTP), descarta la última lista sin drafter y permite préstamos de 128 MiB. Medir capacidades por capa al inicio y tras crecer KV.
- **Formato.** src/core/expert_cache.cpp:23–96 y 148–190. Cinco uint32 little endian, pares (bloque, experto) uint16 desde byte 20 y tabla inversa int32 desde byte 59 412 en este fichero. Índice bloque × 512 + experto, valor posición global desde cero, −1 si ausente en perfiles parciales. El lector comprueba dimensiones, límites, longitud mínima y duplicados, ignora versión y tabla. Nuestro validador exige v1 completa canónica. Se reconstruyeron exactamente los 118 804 bytes, SHA-256 cdf612de5557e82b5e2d85d77dc5cb4e9e4642aba41a73df6ec0a37d00ef89dd. adapter.cpp:32–37 acredita corpus y criterio de popularidad, sin especificar prompts, desempates ni recuento de rechazos. No se ha reproducido la receta original. src/program/generate/adapter.cpp:394–405 puede leer un guardado previo aunque no haya escritor activo para este modelo. Usar expert-profile explícito.
- **Promoción.** experts.cpp:368–415 espera log_done y deduplica por capa y ventana antes de lookup. En src/core/expert_tier_lookup.cpp:168–175,215–270 se cuentan consultas incluso de filas descartadas. stamp_rows restaura las marcas anteriores y aplica recencia solo a filas conservadas. count_use se reinicia al segundo fallo y los usos se dividen por dos al cruzar 128 filas, las consultas a las 256 (tier_policy.hpp:18–32,88). El máximo de solicitudes es 128 por fila. expert_tier_promo_stage.cpp:151–176 exige origen apto, repetición y, en modo por uso, ventaja de dos sobre la víctima. expert_tier_fetch.cpp:42–84 favorece huecos, protege el uso actual en ese modo y combina frecuencia, recencia, tamaño y señales del prompt. Las copias retenidas pueden inhibir la promoción. experts_learn.hpp:14–60 ordena barreras de mezcla, lecturas y copias. Evitar adelantar una sustitución sobre memoria aún en uso.
- **Decode.** session_forward.cpp:482–566,722 y experts.cpp:124–239. GPU calcula router, proyección latente, expertos locales y mezcla. Puede solapar atención y experto compartido con trabajos CPU agrupados por experto, cuantización de activación y resultados en memoria mapeada. Hay comunicación de activaciones, avisos y resultados incluso sin mover pesos. experts.cpp:659–673 copia D2H el registro de elecciones de 28 capas con alineación de 16 bytes por capa. Las promociones pueden copiar pesos H2D aparte. src/kernels/cpu/native_expert.cpp:522–529 ya selecciona MXFP4 AVX2 si encaja, con implementación en mxfp4_avx2_rows.inc. Antes de tocar SIMD medir espera del pool, ancho de banda RAM y distribución de filas por trabajo. Probar afinidad y trabajadores físicos frente a SMT en aislamiento.
- **Prefill.** prompt_routed.cpp:137–187,289–375,398–409 copia elecciones y latentes D2H, estima el reparto usando tiempos observados, envía pesos seleccionados, índices y tablas H2D y recoge resultados CPU desde memoria fijada. Puede cambiar a copiar todos los ausentes. chosen_ antes de choices_.saw da el histograma de esa ruta antes de borrar IDs, sin cubrir otras rutas. prompt_products.cpp:156–167 especifica W4A8 con expansión a E4M3. Distinguir src/prefill/moe_mxfp8.cu del plan FP4 genérico moe_fp4.cu. En decode comprobar con trazas el despacho de router.cu, router_select.cuh y las rutas MXFP4 en src/kernels/cuda/ antes de modificar kernels. Medir espera, ocupación y solapamiento, validar paridad numérica, distribuciones y tests.
- **Contadores.** include/basalt/core/expert_tier.hpp:355–363 da lookups = hits + cpu y offloaded = fetched + peer_hits. fetched aumenta en expert_tier_fetch.cpp:489 y expert_tier_direct.cpp:435,530. promote_pinned solicita claim diferido por otra ruta. session_decode.cpp:239–246 añade copy_hits al numerador. Una ventana totalmente residente puede sumar rutas directamente sin deduplicar. serve/service_finish.py:108–126 redondea fracciones a tres decimales, calcula file_reads/routed, reutilización y TTFT de servidor. serve/service_core.py:133–155 usa predicted_per_second o tasa de pared y aceptados/ofrecidos. No equivalen a bytes, coste crítico ni tokens útiles entregados. Faltan bytes por motivo, esperas, expulsiones, hit por fila y fase, y tiempo hasta pasar pruebas. En diagnóstico separado muestrear PCIe RX/TX del dispositivo con actividad de fondo de escritorio, eventos de copias CUDA y tráfico mapeado, CPU, RSS, VRAM y swap. No sumar copias solapadas como latencia.
- **MTP.** adapter.cpp:108–109 y model.cpp:550–561 limitan borradores por spec−1, profundidad y máximo interno. session_mtp.cpp:279–285 y experts.cpp:543–548 permiten CPU en primer paso bajo condiciones (hasta 96 SM, menos del 75 % MTP en tarjeta, sin peer). Sin ring las contribuciones de RAM del borrador se omiten, según session_forward.cpp:541–551. experts.cpp:620–624 excluye MTP de promociones. Es plausible que aquí persista un beneficio de residencia incluso tras calentamiento. Para medirlo habría que contar los IDs efectivos tras moe_route, tanto w.ids como choices, por paso dentro del grafo y vaciar tras sincronizar. No leer solo el último buffer reutilizado. session.cpp:547–553 conserva un prefijo que incluye el ancla. El número de filas marcadas no es drafts_accepted. src/spec/controller.cpp:57–69 estima aceptación condicional por posición, sin evidencia suficiente de que gobierne esta ruta. docs/models/mistral5.md:286–295 permite en greedy ventanas por coincidencia de hasta 31 propuestas con spec 4 o 15 con 2/3. Separar copia repetitiva, muestreo y gramáticas. Medir tokens confirmados por segundo y coste por posición antes de plantear un límite dinámico.

### Upstream consultado el 30 de diciembre

Última etiqueta pública observada v0.12.0, anotada y resuelta al commit local. [Comparación fijada con main](https://github.com/jesdga95/basalt/compare/v0.12.0...a6767556a3da886d63cc9bfe3f8f0f07e57dd751), 224 commits por delante. Revisar por separado 98f35b39 (tiempos de copias por pasada), 542b52dc y 65d0fe1a (KV y presión de RAM), 72823878 (SDSA con pocas claves) y c25ca3cc (fallo de copia). e4a12b7c afecta al modo tensor. La [documentación de main](https://github.com/jesdga95/basalt/blob/a6767556a3da886d63cc9bfe3f8f0f07e57dd751/docs/configuration/index.md) sigue sin enumerar Mistral en expert-profile-save. La [incidencia 5302](https://github.com/jesdga95/basalt/issues/5302) trata del monitor con residencia completa, coherente con el bypass. Revisión de títulos y documentación, sin validar parches ni asumir que resuelvan este equipo.

### Laboratorio independiente

Desde scripts/basalt-lab, Python 3.11+ y g++ para la prueba. Estos comandos solo preparan copias y datos locales.

```bash
lab=$(mktemp -d)
python3 -B profile_lab.py
python3 -B test_lab.py
python3 -B prepare.py "$lab/base"
python3 -B prepare.py "$lab/trace" --trace
python3 -B config.py "$lab/A" --spec 4
python3 -B bench.py
(cd "$lab/base" && python3 -B -m serve.config_check "$lab/A/basalt_config.json" --json)
```

prepare.py exporta el commit mediante git archive y copia el Dockerfile.test local (CUDA 13.4.3, cinco trabajos, fichero ajeno a Git). Revisar su diff y registrar hash antes de construir. Solo la copia trace cambia experts.cpp, experts.hpp, session_forward.cpp y añade trace.hpp. Crear después imágenes separadas basalt:0.12.0-coder y basalt:0.12.0-coder-trace desde base y trace con Dockerfile.test y BASALT_MODELS=mistral5;qwen4exp. Comparar primero la compilación limpia con la de referencia. Para A/B usar la misma imagen limpia. Contenedor nuevo, /data privado por ensayo, usuario 1000, pesos originales /models:ro, raíz de solo lectura, tmpfs temporal, sin privilegios, clave local independiente, publicar solo 127.0.0.1:18080. No montar data-prod ni secretos de producción. Ningún script invoca Docker ni servicios. No usar build.sh ni measure_mistral.sh existentes.

Solo para diagnóstico con corpus sintético, un proceso, un slot y BASALT_CODER_TRACE=1, el recolector crea /data/windows.txt en exclusiva. Línea numérica con indicador de forward con head positivo, filas, k, máscara y elecciones por capa, fila y ruta. No contiene texto ni IDs de vocabulario. Proteger las trazas como datos derivados. Se lee el registro anterior en learn tras la barrera, sin copias CUDA nuevas. Quedan fuera MTP, prefill masivo, batch y bypass residente. head positivo aproxima verificación y puede incluir frontera de prompt. Una última ventana puede quedar pendiente y una fila sin marca no demuestra rechazo. Contrastar cobertura con contadores antes de entrenar. La escritura síncrona invalida tiempos.

```bash
# Después de la captura, con SLOTS igual a 28 capacidades reales separadas por coma
python3 -B profile_lab.py --train "$lab/train/windows.txt" --holdout "$lab/valid/windows.txt" --slots "$SLOTS" --out "$lab/result"
python3 -B config.py "$lab/B" --profile "$lab/result/coder.prof"
python3 -B bench.py "$lab/runs.jsonl"
```

hist.json separa conservadas, sin marca y consultas únicas. coder.prof ordena por frecuencia conservada manteniendo empates, intercalado y bloque MTP originales. report.json incluye hashes y aciertos sobre consultas únicas, primeras 64 ventanas y resto, para caché fija y LRU de capacidad constante. Ninguna simula fielmente el motor. Solo sirven para filtrar hipótesis. El rechazo de trazas idénticas no detecta proyectos compartidos.

**Pruebas realizadas.** Pasaron experts_learn_test, routed_split_test y decode_copies_test compilados individualmente con g++ -std=c++20 -Isrc -Iinclude desde el árbol Basalt y salida temporal. test_lab.py pasó dos pruebas de formato, corrupción, integración del escritor C++ aislado con 65 ventanas sintéticas, histogramas y simulación. Se verificaron las diferencias de ambos árboles y serve.config_check aceptó A y B con el perfil original como sustituto. bench.py validó una consulta correcta y rechazó cuatro incorrectas o prohibidas. Informe ensayado con 12 registros artificiales. No hay compilación CUDA, imagen creada, perfil entrenado real, comparación de rendimiento ni cvtask nuevo.

### Protocolo pendiente de autorización

1. Pactar ventana exclusiva y restauración del servicio. No competir con producción. Confirmar margen de RAM y disco, reserva 2048 y contexto 262144 en cada inicio. Abortar ante pérdida de fluidez, OOM, presión sostenida de swap, fallos de GPU o reducción del contexto. Mantener intactos contenedor, imagen y datos de producción.
2. Congelar manifiestos por proyecto y familia de tareas antes de capturar. Entrenar solo con proyectos sintéticos de programación de la cobertura anterior. Validar en otros repositorios sin plantillas duplicadas. Reservar SQL de bench.py, cvtask v2, pruebas generales ES/EN, lógica, ciencia, matemáticas y tarea real para evaluación final. Mantener pruebas ocultas fuera del alcance del agente. No ajustar con sus resultados.
3. Referencia con perfil original y spec 4. Comparar 3, 2 y 0 por separado. Fijar modelo, prompts, herramientas, versión de Claude Code, plan, semillas cuando proceda, límites y muestreo. Alternar AB/BA en al menos cuatro pares. Frío significa proceso nuevo y KV vacío, sin vaciar la caché del SO. Caliente significa calentamiento fijo y proceso persistente. Separar prefijo reutilizado de solicitud con KV nuevo y expertos calientes. Medir arranque aparte. Usar entradas cortas, 30k, 60k y 150k con edición verificable y registrar tokens efectivos. Luego comparar perfiles manteniendo spec y política. Medir también sesiones prolongadas y evolución por cuartiles.
4. bench.py imprime la consigna SQL. Evaluar solo respuestas sintéticas en entorno aislado. SQLite en memoria con autorización restringida y límite de operaciones, 32 conjuntos deterministas. JSONL por condición fija con variant A/B, cache cold/warm, rep entero, sql, wall_s, ttft_s, tps, vram_mib, ram_mib y swap_mib (picos). El informe exige tres pares completos como mínimo y muestra mínimo, mediana, máximo y diferencia emparejada si todo pasa. No ejecuta llamadas al servidor. Conservar además fallos, reintentos, herramientas, aceptación, tiempos de prefill y decode, contexto reutilizado y tiempo acumulado hasta solución correcta.
5. Descartar especialización si se diluye en caliente sin reducir tiempo de entrega o si empeora la calidad. Exigir 49/49, revisión ciega de mantenibilidad ≥9,5/10, controles generales y estabilidad. Si hay variación alta, ampliar repeticiones. No separar perfiles por lenguaje sin evidencia en validación independiente.

| Prioridad | Ensayo | Beneficio potencial | Dificultad / riesgo | Evidencia actual |
|---|---|---|---|---|
| 1 | Ventana especulativa y reutilización de prefijos | Alto en ciclos de herramientas | Baja / bajo | Rutas y aceptación variable, efecto sin aislar |
| 2 | Reparto de prefill y presión KV, comparar upstream | Alto con repositorios largos | Media / medio | Copias y préstamos confirmados por código |
| 3 | Perfil único por capa | Medio al inicio, incierto en caliente | Media / bajo con control funcional | Formato validado, sin trazas reales |
| 4 | Residencia MTP y coste de cada propuesta | Posible efecto persistente | Alta / medio | MTP sin promociones, contribución RAM condicional |
| 5 | Pool AVX2, admisión y sustitución | Condicionado a espera CPU y rotación | Media / medio | Agrupación y SIMD ya presentes |
| 6 | CUDA, fusión y planificación de copias | Desconocido hasta perfilar | Alta / alto | Sin medición de saturación ni kernel dominante |

## Ventana experimental autorizada · 30 de diciembre de 2026

El usuario autorizó la construcción de dos imágenes y la interrupción temporal para pruebas GPU. Esta autorización corresponde a esta ventana. Los experimentos usan exclusivamente el equipo local. No se modifican el JSON, la imagen, el contenedor, el servicio ni los pesos de producción. Los reinicios de producción pasan por systemd.

### Construcción y controles

- Se encontró la capa de compilación local 46cd741c13a9, paso 7 de build-0.12.0.log. Su CMakeCache confirmó **solo mistral5**. Se corrigió la previsión de incluir qwen4exp. Coincidieron los hashes de experts.cpp, experts.hpp y session_forward.cpp frente al commit 09a63c28.
- [Dockerfile incremental](scripts/basalt-lab/Dockerfile.incremental) reutiliza los objetos CUDA y recompila C++ con dos trabajos, red deshabilitada y 4 GiB como límite. Tras prepare.py para ambas copias, desde cada copia se usa DOCKER_BUILDKIT=0 docker build --network none --memory 4g --memory-swap 4g -f Dockerfile.incremental -t ETIQUETA . con etiqueta libre. Requiere la misma capa local y la misma base comprobadas. Las imágenes ya construidas son basalt:0.12.0-coder (e84eca39378b) y basalt:0.12.0-coder-trace (ac39b9fa658f). Ambas usan como etapa final la imagen original cc419d65d934.
- El ejecutable recompilado de control declara 09a63c2896-dirty. git diff del constructor de control contra HEAD dio 772 rutas, todas de docs, retiradas por el Dockerfile antes del segundo estampado. SHA-256 del ejecutable original 24d958df78de21802f97bbb0583c46b9e4d0d8eec3f3c00d787c7c70eef439d7 y del control 7504e33d6d908c30784a92d4e7cb159b6ff5a3bd36b034d5c4bbf117ea1a076f. Se midió también la imagen original en aislamiento.
- Datos privados temporales en /tmp/coder.vE70yaZu. Para cada caso config.py crea un /data nuevo con un solo slot, 262144 tokens, fit, 2048 MiB y spec explícito. Pesos /models:ro, clave independiente temporal de solo lectura y puerto 127.0.0.1:18080, raíz de solo lectura y sin capacidades. La unidad transitoria de usuario tiene trampa de restauración y límite de 55 minutos. No reproducir la interrupción sin nueva autorización.
- [Cliente](scripts/basalt-lab/experiment.py) por SSE local, temperatura 0, sin cambiar otros valores de muestreo. wait_ready.py espera loaded, autenticación activa y contexto correcto. Se cronometra desde que se envía la solicitud hasta el cierre del flujo. TTFT incluye razonamiento o llamada a herramienta. Tasa cliente = (salida − 1) / tiempo desde el primer delta hasta el cierre. Excluye carga de pesos y tests. Cada code0 es la primera solicitud de un proceso cargado, sin el calentamiento aritmético de la prueba de 512 MiB. code1 y code2 corresponden al proceso caliente con distinta etiqueta Trial y sin prefijo KV reutilizado. No equivalen a repetir una petición con KV caliente.
- Se reutilizaron la consigna histórica, los tres Trial, la llamada write_file y los [501 casos](scripts/basalt-lab/checks_gaps.txt) de /tmp/basalt-test.NX00VPtU. Python generado se ejecuta en contenedores efímeros sin red, GPU ni montajes, con raíz de solo lectura y límites de memoria, CPU, procesos y tiempo. La prueba SQL usa el evaluador local. Las entradas largas reproducen el relleno histórico y la multiplicación, sin entrenar con esos textos. Se guardan hashes de solicitudes y respuestas finales, sin sus contenidos en el informe. No se ha medido cvtask ni la calidad de un agente completo.
- monitor.py muestrea con paso aproximado de un segundo. anon es memoria anónima del cgroup del contenedor. VRAM y swap son globales del host. nvidia-smi dmon -s t se inició durante la carga del recolector, después de la referencia original. [Informe](scripts/basalt-lab/report.py) agrupa por segundo, toma medianas RX/TX en MB/s y excluye un segundo junto a cada frontera del TTFT. Sin muestras suficientes se deja en blanco. La GPU comparte escritorio, los contadores no integran bytes ni identifican el origen de cada copia.

### Perfil real y contraste offline

[Perfil candidato](scripts/basalt-lab/results/2026-12-30/coder.prof), [histogramas](scripts/basalt-lab/results/2026-12-30/hist.json) y [simulación](scripts/basalt-lab/results/2026-12-30/report.json). Desde scripts/basalt-lab ejecutar python3 -B replay.py para reconstruir el perfil en memoria solo con los conteos y verificar su igualdad binaria. test_lab.py sigue pasando. SHA-256 c24fc62ab5c5f3df425db7f9fa893a891defc363d93c21496f44ae4602712c06.

- Diez consignas sintéticas de TRAIN, 7680 tokens de salida, 3853 de razonamiento. Todas tocaron el límite de 768. Cuatro tareas diferentes de VALID, 3072 tokens, 1538 de razonamiento. Capturas separadas por una petición de descarte, mismo proceso adaptado. Validación fuera del conjunto de construcción, sin reiniciar la residencia. No hay repositorios reales en este corpus inicial.
- La traza incluye diez elecciones por fila y capa. 7668 filas marcadas en construcción, 3066 en validación. 2 147 040 activaciones marcadas de construcción y 764 400 sin marca. La diferencia respecto a los tokens publicados y la frontera con el prompt impiden identificarlas una a una con tokens aceptados. Sin duplicados dentro de cada top-10 observado. Las respuestas truncadas pueden incluir cierre forzado de razonamiento por el servidor. No se usaron las tareas finales para seleccionar expertos.
- La variante ordena las primeras 28 capas por filas marcadas, con MTP intacto. A capacidad observada del recolector se solapan 703 de 2064 posiciones principales como conjuntos. src/core/expert_tier_ram.cpp:878–899 recorre ranked al sembrar y asigna marcas por orden. include/basalt/core/expert_cache.hpp:59–93 exige la lista completa en este tier incluso si el lector genérico permite una parcial.
- En las primeras 64 ventanas de validación la cobertura estática pasa de 41,26 % a 51,53 %. Con LRU pasa de 68,550 % a 68,618 %, solo 23 consultas adicionales de 33 787. Después, de 789 154 consultas, la cobertura fija pasa de 23,57 % a 43,36 %, mientras que LRU da exactamente 517 590 aciertos en ambos casos. La referencia de LRU incluye todos los IDs consultados. El motor usa admisión, frecuencia y marcas de filas conservadas. No trasladar esos porcentajes a Basalt.

### Referencia controlada, imagen original y reserva de 2048 MiB

| Caso | Entrada | Salida | TTFT s | t/s cliente | Total s | Resultado |
|---|---:|---:|---:|---:|---:|---|
| code0 | 122 | 1591 | 1,621 | 91,86 | 18,929 | 501/501 |
| code1 | 122 | 1664 | 0,776 | 92,44 | 18,767 | 501/501 |
| code2 | 122 | 1983 | 0,844 | 96,72 | 21,335 | 501/501 |
| tool | 190 | 2016 | 1,292 | 98,66 | 21,715 | 501/501 |
| SQL | 112 | 418 | 0,799 | 87,91 | 5,543 | 32/32 |
| Contexto corto del barrido | 28742 | 126 | 9,319 | 84,48 | 10,798 | 391 |
| Contexto medio | 57546 | 57 | 18,654 | 91,29 | 19,267 | 391 |
| Contexto largo | 152110 | 68 | 43,957 | 103,74 | 44,602 | 391 |

Media Python 93,67 t/s y mediana 92,44. En este arranque 2175 copias (6,77 GiB), frente a 2581 (8,03 GiB) con 512 MiB en el registro histórico. Todos los expertos tienen respaldo en RAM. La selección automática escogió 17 trabajadores frente a los 26 de la prueba histórica. src/kernels/cpu/pool.cpp:194,561–585 alterna tamaños por bloques y decide por tiempo por byte con preferencia por el menor dentro del margen. El tamaño inicial del pool no identifica los hilos finalmente activos. La reserva, el calentamiento y la generación variaron, por lo que la diferencia no aísla el coste de la reserva.

src/core/tier_reports.cpp:72–85 registró 2 266 283 consultas, 48 050 promociones, 0,0 % bus copy y 41,1 % CPU. expert_tier_fetch.cpp:130 cuenta la reclamación antes de emitir la copia diferida. bus 50%/50% es el reparto interno bus_share_ en dos regímenes, sin relación directa con el porcentaje de saturación medido. Al crecer KV se observaron préstamos que dejaron cero copias en prefill a 152110 tokens.

### Ventana de verificación, con perfil original

Misma imagen recompilada, un arranque por ajuste en orden 4, 3, 2, 0 (intercalado el primer perfil B después de 4). Por fila, tres Trial Python, una llamada de herramienta y SQL. Las cinco solicitudes pasaron en cada ajuste. Tiempos de respuesta sumados sin costes de arranque, validación externa ni las entradas largas. Aceptación agregada ponderada por borradores y media aritmética de t/s y hit en los tres Trial.

| spec | Hilos activos | Copias medias/capa | Aceptación | Hit | Python t/s | Tokens Python | Python s | 5 respuestas s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 17 | 76 | 57,7 % | 59,67 % | 92,53 | 4890 | 56,10 | 79,01 |
| 3 | 26 | 77 | 64,8 % | 62,00 % | 98,38 | 6179 | 65,78 | 95,64 |
| 2 | 26 | 77 | 68,3 % | 62,17 % | 92,67 | 5147 | 58,41 | 85,14 |
| 0 | 17 | 82 | — | 68,13 % | 69,93 | 4833 | 72,11 | 116,52 |

Con spec 0 mejoran residencia y aciertos, se libera el bloque MTP y cae el rendimiento. Con spec 3 se observó el máximo de t/s medio, pero también 5414 tokens de razonamiento en lugar de 4132 con spec 4. La variación de longitud impide elegir una ventana basándose solo en estos totales. No cambiar el valor por defecto sobre esta muestra.

### Contextos largos y PCIe

| Tokens | TTFT original s | TTFT A1 s | TTFT B1 s | RX mediana A1 MB/s | RX mediana B1 MB/s |
|---:|---:|---:|---:|---:|---:|
| 28742 | 9,319 | 9,946 | 9,897 | 7412 | 7481 |
| 57546 | 18,654 | 19,233 | 19,559 | 7390,5 | 7385,5 |
| 152110 | 43,957 | 44,930 | 45,406 | 7185 | 7405 |

Una medición por celda, prefijo reutilizado cero, nueve respuestas correctas. Enlace físico Gen3 ×8 comprobado durante la prueba. En A1 y B1 todas las medianas de RX por generación Python cayeron entre 2350 y 2893 MB/s, frente a las cifras de prefill indicadas. Hay ráfagas intensas y tráfico sostenido en lectura con pcie=0,0 % lógico. No derivar de estas muestras el tiempo de GPU bloqueada. Para 152110 tokens ambos motores prestaron todas las copias disponibles y trabajaron en pasadas de seis bloques de 8192 filas. Priorizar reutilización de prefijos y número de pasadas antes que el orden inicial para TTFT largo.

### Resultado A/B y decisión de cierre

**Conservar producción con el perfil original y spec 4 automático.** La variante coder no alcanza 135–150 t/s. No se ha demostrado una mejora sostenida en generación ni de calidad. La hipótesis de que el orden inicial por sí solo tenga un efecto grande pierde apoyo.

[CSV de las 51 solicitudes evaluadas](scripts/basalt-lab/results/2026-12-30/requests.csv). A y B usan el mismo binario recompilado, spec 4 y perfil de fábrica o coder respectivamente. Orden A1 B1, B2 A2, A3 B3 con el barrido de spec entre el primer y el segundo par. Tres pares de arranques, por debajo de los cuatro propuestos en el diseño. Nueve comparaciones Python emparejadas por Trial y arranque, correlacionadas dentro de cada proceso. Se verificaron los hashes de entrada. Ninguna de las nueve respuestas finales fue idéntica entre A y B.

| Par | Copias A/B por capa en promedio | Trabajadores A/B | Python t/s A/B, media | Tiempo total de tres respuestas s A/B |
|---|---|---|---|---|
| 1 | 76 / 75 | 17 / 26 | 92,53 / 94,50 | 56,103 / 52,592 |
| 2 | 76 / 76 | 26 / 17 | 98,14 / 95,38 | 71,064 / 61,178 |
| 3 | 76 / 76 | 17 / 17 | 95,36 / 97,84 | 52,701 / 53,642 |

| Métrica Python | Fábrica A | Coder B |
|---|---:|---:|
| t/s media en frío, 3 | 94,11 | 94,99 |
| t/s media en caliente, 6 | 95,96 | 96,36 |
| t/s media global | 95,34 | 95,91 |
| Hit medio | 59,80 % | 60,09 % |
| TTFT mediano frío / caliente, s | 1,607 / 0,782 | 1,586 / 0,796 |
| Salida total / razonamiento | 16220 / 13938 | 15174 / 12864 |
| Segundos acumulados | 179,868 | 167,412 |

La media de generación aumenta un 0,59 %. La mediana de diferencias emparejadas es +0,98 t/s con rango −7,36 a +4,83. El hit sube 0,29 puntos en media y cae 0,3 en la mediana de diferencias. B acumula 6,9 % menos tiempo, con 1046 tokens menos y 1074 tokens menos de razonamiento. El único par con el mismo número de trabajadores y copias tarda 0,941 s más en B. No atribuir el ahorro agregado al perfil. La cantidad de razonamiento en el corpus de construcción (50 %) también difiere de Python A (86 %). No especializar más por tecnología con estas evidencias.

**Cobertura y límites.** 30 soluciones directas y 6 mediante herramienta, cada una pasó los mismos 501 casos. Las 36 tenían docstring, anotaciones de entrada y retorno y una llamada de ordenación según el AST. Seis consultas SQL correctas en 32 conjuntos cada una y nueve comprobaciones largas correctas. Todos los finales evaluados fueron stop o tool_calls. Se excluyeron las 15 peticiones de instrumentación. No equivale a certificar mantenibilidad 9,5/10, cvtask 49/49, capacidades generales, KV caliente ni estabilidad durante horas. Las repeticiones son de una sola función y no permiten extrapolar a entrega de repositorios.

**Memoria y servicio.** En el muestreo del laboratorio, mínimo observado de VRAM libre 2056 MiB, apenas 8 MiB sobre la reserva. No garantiza ese margen entre muestras. Durante solicitudes se observaron hasta 48 824 MiB anónimos en el contenedor y un mínimo de 8043 MiB disponibles en el host. Swap global de 1777 al principio a 1932 MiB al final, pico de 1934. Sin OOM ni presión sostenida observada, sin valoración interactiva del escritorio. Inicio de la ventana a las 14:22:50 CET. Restauración iniciada a las 14:50:35 y modelo verificado listo a las 14:51:20, unos 28 min 30 s de ventana. Servicio activo, mismo contenedor d881ff218282, misma imagen cc419d65d934, autenticación activa, /models de solo lectura y JSON con reserva 2048 y sin spec ni expert-profile explícitos. Contenedor experimental retirado y clave temporal vaciada. Imágenes experimentales conservadas.

**Reproducción.** La descripción previa del laboratorio sin Docker corresponde a la fase CPU. Ahora [lab_window.sh](scripts/basalt-lab/lab_window.sh) contiene la secuencia GPU para una futura ventana ya autorizada, con el servicio y el contenedor previamente detenidos. Requiere --exclusive-gpu-window y no gestiona producción. No invocarlo en producción activa. Esta versión reutilizable deriva de la secuencia ejecutada en /tmp, incorpora guardas, captura PCIe desde el inicio y genera el CSV. Se comprobó sintaxis y rechazo sin opción, sin repetir la ventana completa con el envoltorio nuevo. La secuencia utilizada en la ventana original gestionó la restauración de forma separada. Los archivos temporales se pierden al reiniciar. Desde scripts/basalt-lab se puede ejecutar python3 -B report.py /tmp/coder.vE70yaZu mientras existan. Para los binarios, prepare.py reconstruyó ambas copias exactamente tras el ensayo.

**Próximos experimentos por prioridad.**

1. Validar cvtask con plan v2, tests ocultos independientes, revisión ciega y tiempo real con Claude Code sobre la referencia actual. Medir prefijos reutilizados en una serie de ediciones y herramientas. Beneficio potencial alto, riesgo bajo y coste de tiempo alto.
2. Aislar el efecto de pool-workers 17 frente a 26 y spec 3 frente a 4, con órdenes cruzados, misma capacidad, tareas diversas y límites de razonamiento explícitos. Separar reproducción de rutas con longitud fija de calidad con salida libre. Beneficio incierto, dificultad baja. No recortar razonamiento para inflar velocidad.
3. Medir pasadas de prefill, bytes de pesos y esperas con KV reutilizado, comparar el ajuste upstream de coste de copias en otra imagen. Evidencia fuerte de tráfico, beneficio pendiente de demostrar, riesgo medio.
4. Si el perfil se retoma, instrumentar MTP por paso y distinguir razonamiento, herramienta y respuesta con un corpus más largo. El perfil actual deja MTP idéntico. Posponer cambios AVX2 y CUDA hasta aislar coste crítico. Requiere otra autorización para interrumpir servicio o usar GPU intensivamente.

## Fase CPU y diagnóstico v2 · 30 de diciembre de 2026

**Decisión.** Conservar en producción 0.12.0, perfil original y ajustes automáticos. La imagen independiente `basalt:0.12.0-coder-v2` quedó compilada para diagnóstico. No se arrancó. Ninguna inferencia nueva, interrupción del servicio ni modificación de pesos, árbol de Basalt, contenedor, imagen o configuración de producción durante esta fase. El resultado más reciente de referencia con 2048 MiB sigue siendo 93,67 t/s en la prueba Python de la imagen original. El objetivo de 135–150 t/s y la calidad en cvtask siguen pendientes.

### Qué está midiendo la CPU

- El Xeon comprobado tiene un nodo NUMA, 18 núcleos, hermanos SMT i e i+18, 45 MiB de L3 y AVX2, FMA, F16C y BMI2. Carece de VNNI y AVX-512. En la topología observada no aplica la distribución entre varias L3 ni la selección híbrida de núcleos de rendimiento. El llamante también consume trabajo. 17 trabajadores no equivale a fijar un hilo en cada núcleo. `src/kernels/cpu/pool.cpp:93–100,554–585,644–687,750–811` e `include/basalt/kernels/cpu/pool.hpp:182`. En 10 arranques cronometrados anteriores el ajuste automático eligió 17 seis veces y 26 cuatro veces, con un margen del 2 %. Un valor positivo explícito evita esa elección. Dejar la afinidad constante.
- **Corrección a la auditoría inicial.** Para este modelo importa la ruta sin puerta con ReLU al cuadrado limitada. `src/models/mistral5/model.cpp:650–658,712–718`, `src/kernels/cpu/native_expert.cpp:386–406,613–615` y `pool_native.cpp:117–128`. La proyección de subida usa el producto de filas de native_down_rows y luego la activación. La bajada dispersa recibe FP32 y pesos por columnas. La variante por sectores requiere AVX-512 en esta ruta (`src/core/expert_tier_ram.cpp:355–362,436–448`). El registro anterior indicó 29 capas permutadas. La referencia genérica a native_expert.cpp:522 por sí sola no identifica el camino de Nano.
- `src/models/mistral5/experts.cpp:139–211` filtra residentes y agrupa por experto hasta ocho filas por trabajo, priorizando grupos de varias filas. La granularidad AVX2 objetivo es ocho tareas por hilo. En el caso disperso ensayado hay seis grupos de 128 salidas. El cambio upstream de granularidad de filas tiene poco margen en ese reparto.
- **Corrección de métricas.** Los 67,5 GB/s observados del pool son una tasa nominal que carga el bloque entero por trabajo, independientemente de los ceros. No mide tráfico de DRAM. En la rama de pool.cpp:683,805–806 el tiempo atribuido a las dos proyecciones procede de un único reloj repartido en 78 % y 22 %. No inferir el cuello de botella de esas proporciones. Ver también `include/basalt/kernels/cpu/pool_balance.hpp:133–140`.
- **Estimación a partir de trazas anteriores.** Agrupando por ventana, capa y experto, en trozos de hasta ocho filas, el 74,59 % de grupos en construcción y el 76,33 % en validación tienen una fila. Representan 55,31 % y 58,53 % de elecciones. Se usaron train.txt y valid.txt del recolector anterior, incluidas filas descartadas y residentes. Falta medir la mezcla CPU real tras filtrar residentes. No usar estos porcentajes como pesos de un pronóstico de velocidad.

### Comparación AVX2 reproducible

Se contrastó la revisión local 09a63c28 con dos cambios MIT del [producto de subida](https://github.com/jesdga95/basalt/commit/0bd1339981f17ea949b3d0dacce6a962cf9e9f2b) y [acumuladores de bajada](https://github.com/jesdga95/basalt/commit/66e22b5967b02f277196600eeebc2be8012e693b) para una fila. Se conservaron los diffs y la licencia en [v2](scripts/basalt-lab/v2/). En la consulta de upstream seguía figurando v0.12.0 como última etiqueta, con 224 commits hasta [a6767556](https://github.com/jesdga95/basalt/tree/a6767556a3da886d63cc9bfe3f8f0f07e57dd751). El [cambio TP2](https://github.com/jesdga95/basalt/commit/72823878b743ae7e2ec02eecd7b884cbf2c66118) requiere dos GPU. La [calibración del coste de copias](https://github.com/jesdga95/basalt/commit/98f35b3942c0707079c185d136338f829f42701f) contempla copias prestadas. Queda por probar su utilidad a 30–150 k tokens en Gen3 ×8. Consultar también la [precisión de Mistral 5](https://github.com/jesdga95/basalt/blob/a6767556a3da886d63cc9bfe3f8f0f07e57dd751/docs/precision/mistral5.md).

[Ensayo C++](scripts/basalt-lab/v2/compare.cpp) con GCC 13.3, O3, AVX2, FMA y F16C, un hilo en CPU lógica 15, sin pesos reales. Semilla 527, 40 matrices de 1 671 168 bytes, dimensiones 768 y 4096. Subida con entrada Q8_0 por trozos de 255 salidas y resto, sin activación. Bajada en seis partes con porcentajes sintéticos de valores no nulos. **640 comparaciones finitas e idénticas bit a bit**, 40 matrices × 4 casos × 1–4 filas. Esto cubre solo las dos funciones aisladas.

[96 mediciones](scripts/basalt-lab/v2/avx2.csv) con una o dos filas y una o cuarenta matrices. Seis bloques ABBA o BAAB alternos por condición. Ahorro de tiempo = 100 × (1 − tiempo parcheado / original). Resumen para una fila y 40 matrices, unos 64 MiB de pesos sintéticos.

| Operación | Mediana | Mínimo a máximo |
|---|---:|---:|
| Subida | −1,68 % | −4,31 a +3,44 % |
| Bajada 5 % | +0,01 % | −3,83 a +15,33 % |
| Bajada 18 % | −3,29 % | −57,00 a +32,05 % |
| Bajada 50 % | +5,52 % | −5,60 a +12,59 % |

Con una matriz y una fila, subida +0,04 % y bajada al 18 % −2,34 %. Variabilidad alta, sin ventaja general demostrada. No extrapolar a concurrencia, memoria compartida, calidad ni tokens/s. Se excluyen ambos cambios de coder-v2. Dockerfile.avx2 es una receta opcional sin construir.

### Qué cuenta MTP y cómo comprobarlo

`src/program/serve/batch_plan.cpp:6–9` limita max(T, 2) por el espacio disponible, hasta most−1. Con spec 4 puede solicitar dos o tres propuestas si hay espacio. La búsqueda de sufijos puede evitar el lanzamiento. `src/models/mistral5/session_internal.hpp:233–235` habilita rondas medidas. `src/spec/draft_policy.cpp` considera confianza, tiempos y coincidencias. `src/program/serve/slot_window.cpp:73–157,316–317,352–378,510–547` combina redes, sufijos y gramática. **La aceptación histórica del servidor mezcla orígenes** al contar T−1 y max(0, emit_a). No permite calcular la aceptación exclusiva del paso 3 de MTP. El registro opcional draft-log incluye líneas W con T, a, origen por sufijo, tiempos y confianza, además de líneas K para omisiones.

[Instrumentación](scripts/basalt-lab/v2/diagnostics.py) aplicada a otra copia limpia de 09a63c28. Requiere BASALT_CODER_STATS=1, un slot y un directorio /data nuevo por proceso. Los contadores propios solo escriben números.

- `mtp.csv` acumula las diez elecciones de cada paso del borrador, incluso cuando no se ofrece o acepta. En `session_mtp.cpp:267–301,319–377` se copia desde choices si hay ring fuera de tarjeta, o desde w.ids según `session_forward.cpp:545–566`. Son 40 bytes D2H por paso en el flujo lateral antes de la unión, 120 bytes de memoria fijada. Se comprueba rango y unicidad tras la sincronización de draft_end. Solo el primer paso puede esperar al pool bajo las condiciones de experts.cpp:543. No se atribuye aceptación a un experto individual.
- `cpu_jobs.csv` cuenta visitas y trabajos de una a ocho filas tras agrupar, con la capa MTP separada. Puede incluir ventanas de prompt que pasen por el mismo servidor de CPU. No mide el prefill masivo, latencia o bytes. Ambos CSV requieren cierre ordenado.
- `verify.txt` guarda por ventana T, a, aceptación contabilizada, emisiones, filas conservadas, indicadores de sufijo y gramática, propuestas neuronales de la ventana y disponibles. [analyze.py](scripts/basalt-lab/v2/analyze.py) separa gramática, ancla, copia, MTP y otros. En MTP calcula propuestas, pasos alcanzados y aciertos de prefijo por posición a partir de a. Tras un rechazo se excluyen los pasos siguientes del denominador condicional. No confundir este recuento con lo emitido tras aplicar límites. No hay correlación por petición en los histogramas agregados.
- Falta validar en GPU la captura y reproducción de grafos, las rutas efectivas y el vaciado al detener el laboratorio. Rechazar tablas incompletas. No usar tiempos instrumentados para clasificar configuraciones.

### Reproducción y límites operativos

Desde el proyecto, sin servicio ni GPU para estas comprobaciones locales de CPU.

```bash
cd scripts/basalt-lab
python3 -B test_lab.py
python3 -B v2/test_v2.py
python3 -B v2/analyze.py
d=$(mktemp -d)
bash v2/prepare_v2.sh "$d/src"
python3 -B v2/matrix.py "$d/matrix"
# Tras una futura captura completa
# python3 -B v2/analyze.py --diagnostic "$laboratorio/diag17"
```

Pasaron dos pruebas anteriores y tres de v2. Se comprobó que las copias stock, diag y los fuentes avx2 se regeneran sin diferencias. Las 26 configuraciones pasaron la validación estática de serve.config_check.problems. La serie y los contrastes se ensayaron con datos artificiales y registros anteriores. El script de ventana pasó bash -n y rechazó la invocación sin autorización explícita. Sigue pendiente la ejecución integral.

Receta utilizada con el compilador local 46cd741c13a9, dependiente de la capa intermedia conservada del laboratorio anterior. El primer comando mide CPU. Reservar la compilación Docker para mantenimiento y emplear una etiqueta nueva si se reconstruye. No hace falta recompilar para la próxima ventana.

```bash
cd "$d/src"
docker run --rm --user 1000:1000 --cpus=1 --cpu-shares=64 --cpuset-cpus=15 \
  --memory=1g --memory-swap=1g --network none --read-only --tmpfs /tmp:exec,size=128m \
  --cap-drop ALL --security-opt no-new-privileges -v "$PWD:/lab:ro" \
  --entrypoint /usr/bin/nice 46cd741c13a9 -n 15 bash /lab/compare.sh > probe.csv
cd diag
DOCKER_BUILDKIT=0 docker build --network none --cpu-shares=64 --cpu-period=100000 \
  --cpu-quota=90000 --memory 2g --memory-swap 2g -f Dockerfile.v2 -t basalt:0.12.0-coder-v2 .
```

La imagen de diagnóstico e1b2e4fc7576 se compiló con un trabajo simultáneo. Durante la preparación de capas la swap global aumentó de unos 1,9 GiB a 3795 MiB en la comprobación de las 15:23 CET. Lectura posterior 3682 MiB. No se puede atribuir a un único proceso ni descartar latencia transitoria. Los límites de compilación no cubren al daemon completo. A las 15:23, 10 053 MiB disponibles, sin intercambio en dos intervalos de un segundo, presión a 10 s nula y contador oom_kill en cero. Sin vaciar swap ni tocar parámetros. mistral.service activo, mismo arranque desde las 14:50:35 CET, imagen cc419d65d934 y comprobación /health satisfactoria con autenticación y contexto 262 144.

### Próxima ventana propuesta, todavía sin autorización

1. Comprobar ausencia de usuarios activos, memoria disponible, presión y estado del escritorio. Confirmar autorización para detener temporalmente mistral.service y usar la GPU. Preparar restauración externa incluso ante error. El [script](scripts/basalt-lab/lab_window.sh) exige producción detenida y no la gestiona. La opción de esta fase sería `bash scripts/basalt-lab/lab_window.sh --exclusive-gpu-window --v2-short` desde el proyecto. Pesos de solo lectura, clave temporal, interfaz local 18080, perfil original, contexto 262 144 y reserva 2048 MiB en todos los casos.
2. Diagnóstico con 17 y 26 trabajadores y spec 4 en coder-v2. Verificar los ficheros antes de continuar. Medición separada en coder sin instrumentación con 17/4, 26/3, 26/4 y 17/3. Tres pruebas Python por arranque, una herramienta y SQL, con validación funcional, memoria, PCIe, TTFT y tiempo completo. Estimación de 13–18 minutos con restauración según arranques y duraciones anteriores. Si hay errores, presión o pérdida de fluidez, finalizar el laboratorio y recuperar producción. Comprobar servicio, contenedor, parámetros y modelo cargado.
3. [screen.py](scripts/basalt-lab/v2/screen.py) contrasta solicitudes y tokens de prefijo, exige coincidencia del pool configurado con el registro y separa el primer caso de los posteriores. Solo compara tiempos por pares si coinciden capacidad media y GiB publicados al abrir el tier. Estas cifras redondeadas no garantizan igualdad por capa. Un arranque por celda solo permite seleccionar candidatos. Antes de decidir, repetir en orden inverso con al menos tres arranques por celda y varias tareas independientes. La matriz completa de 24 combinaciones de tiempo queda fuera de esta ventana. No entrenar perfiles con el material de evaluación.

| Prioridad | Oportunidad | Beneficio potencial | Dificultad / riesgo | Evidencia y criterio |
|---|---|---|---|---|
| 1 | Tiempo hasta código correcto, prefijos en Claude Code y cvtask independiente | Alto para entrega | Media / bajo | Historial de 0.10.0. Falta 49/49 y revisión ciega de 0.12.0 |
| 2 | Ajustar trabajadores y ventana de verificación | Incierto, fácil de contrastar | Baja / bajo | La selección automática varía y la longitud de razonamiento también. Medir primero el ensayo corto |
| 3 | Reducir pasadas de prefill y reutilizar KV | Alto en contextos largos | Media / medio | RX sostenida y pasadas observadas. Probar el cambio upstream en aislamiento |
| 4 | Residencia MTP y utilidad del tercer paso | Incierto | Alta / medio | Sin promociones en MTP. Exigir cobertura, aceptación condicional y coste por token emitido |
| 5 | Kernels AVX2, CUDA o nuevos perfiles por lenguaje | Sin mejora general acreditada | Alta / medio a alto | Datos CPU ruidosos y perfil inicial con efecto pequeño. Reabrir solo tras medir esperas y mezcla real |

## Ventana GPU v2 autorizada · 30 de diciembre de 2026

El usuario autorizó las seis ejecuciones cortas y la restauración de producción incluso ante error. A las 15:36:05 CET se inició la parada temporal de mistral.service tras comprobar el modelo cargado, la identidad de las imágenes, la disponibilidad de los puertos, cero conexiones establecidas y la restauración mediante systemctl. Supervisor temporal de usuario con trampa de salida y límite de 19 min para el laboratorio. Mismo modelo en solo lectura, perfil original, un slot, 262 144 tokens, reserva de 2048 MiB y temperatura cero. Los dos diagnósticos usaron e1b2e4fc7576. Las cuatro celdas de rendimiento usan e84eca39378b sin contadores adicionales. Se excluyen del cronometraje los diagnósticos y el arranque.

### Validación de la instrumentación

- Los dos procesos cerraron de forma ordenada y escribieron cpu_jobs.csv, mtp.csv y verify.txt. [reconcile.py](scripts/basalt-lab/v2/reconcile.py) cotejó por petición 3030 y 3292 ventanas respectivamente. Las diez peticiones cuadran con decode_windows, draft_n y draft_n_accepted. El registro nativo draft.log incluye una primera ventana adicional de ancho uno por petición. Tras descontarla, coinciden en orden las ternas de ancho, prefijo aceptado y origen por sufijo. Hay un token más en cada respuesta que en la suma de emisiones del recorrido de slots. No contar esa diferencia como rechazo. La ruta de admisión puede pasar por `src/program/serve/session_request.cpp:210–221`.
- Coinciden los totales por posición del histograma MTP y las propuestas neuronales disponibles en las ventanas. Se comprobaron índices y unicidad durante el ensayo. No se midió cuántos lanzamientos usaron gráficos capturados frente a ejecución directa.
- Las dos configuraciones abrieron 2175 posiciones en la misma distribución por capa, 138 en MTP. Las elecciones del paso 1 dentro de las primeras 138 posiciones del perfil fueron 7657/29960 y 8306/32650. Sus complementos coinciden exactamente con los 22 303 y 24 344 trabajos CPU de la capa 28. También coinciden las visitas al anillo con los pasos 1 calculados. En pasos 2 y 3 esa lista cubre 26,4–27,1 % de elecciones. No son porcentajes de tiempo. No se aprendió ningún orden con las peticiones de evaluación.
- Capas 0–27, trabajos reales de CPU con una fila entre todos los trabajos, 687 959/840 393 (81,86 %) y 730 473/887 172 (82,34 %). Ponderados por filas, 64,46 % y 65,61 %. Incluyen las ventanas de prompt que pasaron por este recorrido. La estimación previa sin filtrar residentes infravaloraba su frecuencia.

### MTP, resultados medidos y nueva hipótesis

Los calculados incluyen todas las rutas. Las columnas siguientes solo cuentan verificación neuronal pura, excluidas gramática y copia. Una propuesta puede no llegar a probarse por un rechazo anterior. La última columna mide aciertos por trabajo calculado en esta vía. No estima el ahorro de quitar el paso.

| Trabajadores | Paso | Calculados | Propuestos | Alcanzados | Aceptados | Aceptados / alcanzados | Aceptados / calculados |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 17 | 1 | 2996 | 2933 | 2933 | 2118 | 72,21 % | 70,69 % |
| 17 | 2 | 2996 | 1807 | 1478 | 1026 | 69,42 % | 34,25 % |
| 17 | 3 | 1860 | 593 | 414 | 280 | 67,63 % | 15,05 % |
| 26 | 1 | 3265 | 3120 | 3120 | 2367 | 75,87 % | 72,50 % |
| 26 | 2 | 3265 | 2050 | 1712 | 1186 | 69,28 % | 36,32 % |
| 26 | 3 | 2095 | 664 | 480 | 336 | 70,00 % | 16,04 % |

**Hipótesis exploratoria, formulada tras diag17.** La decisión de cuántos borradores calcular en `src/program/serve/slot_window.cpp:358–378` se toma antes de que `src/spec/draft_policy.cpp:212–244` elija cuántos verificar en la ronda siguiente. En una GPU, `src/models/mistral5/session_mtp.cpp:319–377` ejecuta la cadena por adelantado. draft_end recibe DraftNeed sin utilizarlo. Cambiar solo el umbral de verificación podría desperdiciar propuestas ya calculadas.

| Ancho previo incluido el ancla | Aciertos del paso 3 / calculados con 17 | Con 26 |
|---|---:|---:|
| 3 | 120/1223 (9,81 %) | 142/1398 (10,16 %) |
| ≥4 | 160/637 (25,12 %) | 194/697 (27,83 %) |

El patrón se repite sobre las mismas entradas y distinta generación. No es validación independiente. Una futura variante podría pedir dos borradores tras ancho 3 y mantener tres tras ancho ≥4, conservando el verificador. Medir antes el coste marginal y comprobar si perder oportunidades de aceptación, alterar la secuencia de ventanas o cambiar la longitud de razonamiento anula el ahorro. No inferir una ganancia de tokens/s con estos cocientes.

### Rendimiento sin instrumentación y decisión

[20 solicitudes cronometradas](scripts/basalt-lab/results/2026-12-30/v2/requests.csv) · [Resumen, capacidades por capa y conciliación de los diagnósticos](scripts/basalt-lab/results/2026-12-30/v2/summary.json) · [Histogramas agregados de CPU y MTP](scripts/basalt-lab/results/2026-12-30/v2/). Material exclusivo de evaluación, sin texto ni credenciales. Mientras existan los temporales se puede regenerar el resumen con `python3 -B scripts/basalt-lab/v2/reconcile.py --suite /tmp/basalt-coder.zl8wCTBP`. Las entradas temporales no son persistentes.

Orden de ejecución real. t/s es la media aritmética de las tres tasas Python del cliente, incluyendo razonamiento. TTFT es del cliente, primero en frío y luego mediana de las otras dos peticiones. El tiempo total suma las cinco solicitudes, sin los tiempos de arranque del motor ni de ejecución de los validadores. No mide duración de una sesión de Claude Code.

| Hilos del pool / spec | Copias | Python t/s | TTFT frío / caliente s | Python s | Herramienta s | SQL s | Total s | Tokens / razonamiento total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 17 / 4 | 2175 | 94,17 | 1,639 / 0,808 | 52,071 | 36,003 | 4,752 | 92,826 | 8452 / 7246 |
| 26 / 3 | 2204 | 95,65 | 1,582 / 0,751 | 52,746 | 20,530 | 5,685 | 78,961 | 7142 / 5909 |
| 26 / 4 | 2175 | 96,09 | 1,574 / 0,7645 | 57,733 | 21,657 | 5,143 | 84,533 | 7733 / 6475 |
| 17 / 3 | 2204 | 95,39 | 1,631 / 0,7855 | 50,553 | 18,103 | 5,287 | 73,943 | 6655 / 5434 |

**Misma capacidad inicial al variar el pool dentro de cada spec.** Se cotejaron las 29 capacidades, además de los GiB y la media publicada. Las diferencias emparejadas de 26 menos 17 en los tres casos Python dieron las siguientes medianas.

| Spec | Diferencia t/s | Diferencia TTFT | Diferencia de duración |
|---|---:|---:|---:|
| 4 | +1,59 | −44 ms | +0,967 s |
| 3 | +0,06 | −49 ms | +0,698 s |

**Interpretación.** 26/4 tuvo la tasa Python más alta. 17/3 dio el menor tiempo acumulado y el menor tiempo Python. Con spec 4 se generaron 657 tokens Python adicionales al subir a 26 trabajadores, 645 de razonamiento. Con spec 3 fueron 237 adicionales, 241 de razonamiento. La diferencia entre los totales de 17/4 y 17/3 fue 18,883 s, de los que 17,900 s procedieron de una única llamada a herramienta. Esta última generó 3445 frente a 1693 tokens. Con spec 3 se abrieron 29 copias más que con spec 4 y dos más en MTP. Evitar atribuir el tiempo ahorrado a la configuración. Las medianas de RX por petición Python variaron entre 1868 y 3219,5 MB/s. El acierto medio de expertos por celda estuvo entre 59,47 y 60,27 %.

**Cobertura.** Un solo arranque por celda. Las cinco entradas se cotejaron por hash en las seis ejecuciones. Todas con cero tokens de prefijo reutilizados. Caliente se refiere al proceso tras la primera petición. Las cuatro respuestas de cada caso Python cronometrado difieren entre sí. Las 30 solicitudes pasaron, incluidas las diez instrumentadas. Las 18 respuestas directas y las seis mediante herramienta superaron los mismos 501 casos cada una. Seis respuestas SQL superaron 32 conjuntos cada una. No valida cvtask 49/49, la nota de mantenibilidad, otros lenguajes, contexto largo ni estabilidad durante horas. Las seis pruebas locales de test_lab.py y v2/test_v2.py pasaron, incluida la detección de discrepancias artificiales al cotejar contadores.

**Restauración verificada.** Cierre del laboratorio con código 0 y restauración iniciada a las 15:49:14 CET. Modelo listo a las 15:49:59, 13 min 54 s desde la parada. Mismo contenedor d881ff218282, imagen cc419d65d934, hash del JSON idéntico, modelos en solo lectura, clave habilitada, contexto 262 144, reserva 2048 y sin pool-workers, spec ni expert-profile explícitos. Sin contenedor de prueba ni listener en 18080 y fichero de clave temporal vacío. En 744 muestras del laboratorio se observaron como mínimo 2524 MiB de VRAM libre y 9187 MiB de RAM disponible, con hasta 48 336 MiB anónimos en el contenedor. Swap global antes y después de la ventana 3660 y 3055 MiB. Sin OOM ni señal de parada por presión. No se comprobó interactivamente la fluidez del escritorio y puede haber caídas entre muestras.

**Decisión de continuidad.** Conservar producción sin ajustes. 17/3 es candidato a repetir, con el control automático actual, 17/4 y órdenes cruzados. Priorizar una validación independiente de tiempo hasta solución correcta con cvtask, pruebas ocultas y revisión ciega. Contrastar la hipótesis del tercer borrador en otra copia solo tras medir coste marginal. No usar estos histogramas para construir perfiles. No se alcanzaron 135–150 t/s. Esta autorización de seis arranques ya está consumida. Cualquier nueva parada o prueba GPU intensiva requiere una ventana nueva.

### V3 en preparación · comprobaciones locales sin GPU

La [regla experimental](scripts/basalt-lab/v3/coder_mtp.hpp) solo se activa con `BASALT_CODER_MTP=1` en la copia modificada. En una ventana elegible de ancho 3 con dos borradores neuronales usados de tres disponibles, reduce de tres a dos los solicitados para el siguiente paso. Si después solo hay dos disponibles, conserva la decisión original del motor. El [parche](scripts/basalt-lab/v3/prepare_v3.py) limita el cambio a un único slot, muestreo greedy y ventana máxima 4, con exclusiones para gramática, copia y otras políticas del motor.

Se preparó una copia temporal de la revisión fijada y se comprobó la sintaxis de slot_window.cpp con g++ en C++20 y las cabeceras CUDA 12.6. Las cuatro pruebas de `python3 -B scripts/basalt-lab/v3/test_v3.py` cubren la activación, la recuperación del ancho original, el cálculo con datos sintéticos y casos de exclusión o datos ausentes. También pasaron las seis pruebas anteriores.

El [análisis de sensibilidad](scripts/basalt-lab/v3/replay.py) necesita los registros originales de diag17 y diag26, ausentes en esta sesión. Los agregados conservados no permiten reconstruir los tiempos por ventana. Quedan pendientes la medición del coste marginal y la validación del motor completo. Sin nueva ejecución GPU, cambios de producción ni estimación de mejora.

### V3 · ventana GPU del 30 de diciembre de 2026, 20:58–21:11 CET

Se compiló la imagen local 3a4a462cea00. Dos diagnósticos y cuatro series cronometradas con 17 hilos, spec 4 y un slot. El diagnóstico v2 registró 539 ventanas candidatas aproximadas y 64 terceros borradores aceptados. La diferencia de medianas posterior a la verificación fue 0,376 ms. El umbral de equilibrio estimado varió de 0,315 a 1,100 ms según el ahorro atribuido a la verificación. No se aisló el coste marginal. El diagnóstico v3 confirmó 280 reducciones y se cotejó cada decisión con la regla.

| Regla, en orden de ejecución | Copias | Python t/s | Cinco tareas, s | Tokens |
|---|---:|---:|---:|---:|
| Desactivada 1 | 2001 | 104,67 | 74,582 | 7390 |
| Activada 1 | 2030 | 111,85 | 77,120 | 8117 |
| Activada 2 | 2030 | 105,69 | 74,212 | 7425 |
| Desactivada 2 | 2030 | 108,27 | 69,386 | 6851 |

[Solicitudes cronometradas](scripts/basalt-lab/results/2026-12-30/v3/requests.csv) y [resumen](scripts/basalt-lab/results/2026-12-30/v3/summary.json). Las 30 solicitudes pasaron, con entradas cotejadas. La media de seis tasas Python pasó de 106,47 a 108,77 t/s. El tiempo acumulado de diez peticiones pasó de 143,968 a 151,332 s. Se generaron 1301 tokens adicionales, 1198 de razonamiento. La diferencia de capacidad inicial y la variación entre repeticiones impiden atribuir la mejora de tasa a la regla. Conservar producción sin cambios.

Se inició la restauración a las 21:10:50. Servicio listo en 45,2 s, mismo identificador de contenedor y hash de configuración, clave habilitada y contexto 262144. Ventana finalizada.

En las 686 muestras de v3 se observaron como mínimo 2152 MiB de VRAM libre y 6992 MiB de RAM disponible. El pico de memoria anónima fue de 48 320 MiB. No hubo uso de swap en las muestras. Las dos series activas y el último control compartieron las mismas 29 capacidades por capa. Ese control completó las cinco tareas más rápido que cualquiera de las dos series activas.

### Cómo reproducir v3 en este equipo

Desde la raíz del repositorio, las pruebas locales requieren Python y g++. La preparación exporta la revisión fijada desde el repositorio local de Basalt. La compilación usa la caché local de Docker `46cd741c13a9` y la imagen base `basalt:0.12.0`.

```bash
cd scripts/basalt-lab
python3 -B test_lab.py
python3 -B v2/test_v2.py
python3 -B v3/test_v3.py
work=$(mktemp -d)
python3 -B v3/prepare_v3.py "$work/src"
docker build --network=none -f "$work/src/Dockerfile.v3" -t basalt:0.12.0-coder-v3 "$work/src"
```

La serie requiere también las imágenes locales `basalt:0.12.0-coder` y `basalt:0.12.0-coder-v2` de las fases anteriores. El laboratorio usa el puerto local 18080 y monta los pesos en solo lectura. El script comprueba que producción esté detenida. **La restauración de Mistral corresponde al proceso que invoca el laboratorio.** En esta ventana se usó una trampa de salida para arrancar el servicio incluso ante errores. Se comprobaron antes las conexiones, el estado del servicio y la disponibilidad de las imágenes.

En una nueva ventana autorizada, con el servicio ya detenido y la restauración preparada, ejecutar desde el mismo directorio lo siguiente.

```bash
bash lab_window.sh --exclusive-gpu-window --v3-short
```

El script imprime la carpeta temporal antes de redirigir el registro a `window.log`. Crear un archivo vacío llamado `finish` en esa carpeta interrumpe la serie antes del siguiente arranque. Al terminar, restaurar el servicio y comprobar `python3 -B wait_ready.py 8080`, el identificador de contenedor y el hash de la configuración. Verificar que se retiró el contenedor temporal y se vació la clave.

Con la ruta impresa guardada en `lab`, regenerar los resultados en un directorio nuevo mediante `python3 -B v3/summary.py "$lab" "$lab/export"`. El análisis requiere los registros y las respuestas originales de las seis ejecuciones. Conservar en Git únicamente el CSV y el JSON de la exportación v3. Los temporales contienen código generado y trazas de diagnóstico.

## Revisión independiente de v3 y decisión de continuidad · 30 de diciembre de 2026

**Mantener v3 desactivada. Priorizar la referencia de cvtask con 0.12.0.** Se regeneraron los dos archivos de resultados desde las seis series de `/tmp/basalt-coder.8QVVShj4` mediante v3/summary.py. La comparación binaria con los archivos del commit c748365 no mostró diferencias. Pasaron las cuatro pruebas de v3. No se repitió inferencia en esta revisión.

| Solicitudes cronometradas | Desactivada, s | Activada, s | Diferencia, s | Diferencia de tokens | De ellos, razonamiento |
|---|---:|---:|---:|---:|---:|
| Python (6 por condición) | 97,560 | 111,141 | +13,581 | +1736 | +1629 |
| Herramienta (2) | 35,448 | 30,894 | −4,554 | −303 | −309 |
| SQL (2) | 10,960 | 9,297 | −1,663 | −132 | −122 |
| Total (10) | 143,968 | 151,332 | +7,364 | +1301 | +1198 |

La tasa Python media subió un 2,16 % y el tiempo Python acumulado aumentó un 13,92 %. En las cinco tareas juntas el aumento de tiempo fue del 5,12 %. Comparando solo las últimas dos series con idéntica capacidad, on2 tardó 4,826 s más que off2 y bajó de 108,27 a 105,69 t/s en Python. Dos arranques por condición, una función Python y distintas longitudes de razonamiento impiden extraer una conclusión causal. No comparar tasas absolutas con v2 como si fueran un A/B entre motores.

**Alcance de la regla.** [check.py](scripts/basalt-lab/v3/check.py) ahora delimita las peticiones mediante decode_windows, comprueba los finales y coteja los borradores solicitados con los disponibles en la ventana siguiente dentro de cada petición. Estas comprobaciones corresponden al ensayo corto con espacio de contexto suficiente. El diagnóstico onDiag dio los siguientes recuentos.

| Petición | Ventanas | Elegibles según los filtros | Reducciones |
|---|---:|---:|---:|
| code0 | 674 | 660 | 40 |
| code1 | 568 | 557 | 92 |
| code2 | 887 | 867 | 133 |
| tool | 588 | 0 | 0 |
| sql | 185 | 179 | 15 |

La regla cambió 280 de 2902 decisiones (9,65 %). La única llamada a herramienta instrumentada quedó fuera en su totalidad. El registro no distingue qué filtro la excluyó. No atribuirle el ahorro medido en las llamadas a herramienta sin instrumentación ni generalizar a todas las herramientas. La condición greedy y las exclusiones de gramática hacen especialmente importante comprobar la cobertura en el cliente real. Mantener intactas las restricciones de gramática.

### Próximo ensayo propuesto, pendiente de autorización

1. Reproducir la referencia de [LOCAL-QUALITY.md](LOCAL-QUALITY.md) con Basalt 0.12.0 original, ajustes automáticos, 262 144 tokens, reserva de 2048 MiB y el plan v2 ya guardado. Priorizar tiempo hasta solución válida. Preservar el mismo protocolo de seis fases con Claude Code y pruebas ocultas independientes. Medir duración por fase, reintentos, herramientas, tokens de entrada, prefijo reutilizado, TTFT, generación y memoria. Comparar con 33,6–36,9 min históricos solo como contexto.
2. Antes de ejecutar, adaptar una copia de `~/strata-poc/bench/cc/run_cc.sh` para el puerto aislado, credencial efímera y directorio nuevo. El original apunta a 8080, crea commits por fase y al reanudar puede descartar trabajo. No ejecutarlo sobre un directorio existente. Aislar el agente de los tests ocultos, credenciales y soluciones anteriores. No usar evaluadores externos de pago. Una revisión local ciega debe consignar la diferencia de evaluador con las notas históricas.
3. Exigir 49/49 y revisión de mantenibilidad antes de considerar cambios. Si dominan las lecturas repetidas, medir prefijos y pasadas de prefill. Si domina decode y hay suficiente cobertura de ventanas elegibles, contrastar 17/3 y el control automático en orden cruzado y con varias tareas. Posponer otra variante MTP hasta demostrar beneficio reproducible en tiempo total sin regresiones. No se autoriza otra ventana GPU con esta revisión.

## Preparación del benchmark cvtask para 0.12.0 · Claude Code, 30 de diciembre de 2026

**Preparado y probado en CPU. Sin inferencia, sin GPU y sin tocar producción.** Producción comprobada en solo lectura: `mistral.service` activo, contenedor `mistral` (d881ff218282) con `basalt:0.12.0`, contexto 262 144, autenticación obligatoria (401 sin clave). Código en [scripts/basalt-lab/cvtask/](scripts/basalt-lab/cvtask/README.md).

### Qué se reutiliza y qué cambia respecto a run_cc.sh

- **Mismo protocolo.** Plan v2 de Opus ya guardado (`bench/cvtask/plan-opus2/PLAN.md`, sin regenerar), `SPEC.md`, seis fases, una sesión nueva de `claude -p` por fase, puerta automática idéntica (tests verdes, entrada `## Step N`, tests nuevos, alcance, tests prometidos en PROGRESS.md), hasta tres intentos, compactación a 150 000 y salida máxima de 32 000. El código de partida sale de `git archive HEAD` de vision-ad (c821389, árbol limpio), equivalente a la copia de archivos del histórico.
- **Sin Git.** Cada fase aceptada es un punto de recuperación en `ckpt/<fase>/` y el alcance se comprueba contra un manifiesto SHA-256 de la copia original. `--resume` solo actúa sobre una carpeta creada por el propio lanzador. Reconstruye `work/` desde la copia de solo lectura `base/` y el último punto de recuperación, y descarta la fase sin terminar.
- **Rechazos.** Una carpeta existente, el puerto 8080, la falta de clave del laboratorio y las rutas dentro de `strata-poc`, `projects` o carpetas de configuración. También aborta si el servidor no sirve `mistral5-nano`.
- **Aislamiento con bubblewrap.** El agente no tiene red propia: un relé de bytes hacia 127.0.0.1:18080 es su única salida. `/tmp`, `/run` y `/home` son privados. Solo ve el espacio de trabajo, su propia carpeta de configuración (nueva para cada ejecución), el binario de Claude Code y el entorno Python de vision-ad en solo lectura. No ve `~/strata-poc` (pruebas ocultas, referencia, ejecuciones anteriores), este repositorio, `~/.claude*`, `~/.ssh`, la clave de producción ni las carpetas `base/`, `logs/` y `ckpt/` de su ejecución. Sin `ANTHROPIC_API_KEY`, por lo que no hay alternativa de pago. La clave efímera del laboratorio está en su entorno porque Claude Code la necesita. Solo abre el servidor de laboratorio y se vacía al cerrar la ventana.
- **Compatibilidad.** Claude Code local 2.1.358 (el histórico usó 2.1.332). Conserva `--max-turns` (oculta), `--output-format stream-json`, `--strict-mcp-config` y las variables `CLAUDE_CODE_AUTO_COMPACT_WINDOW` y `CLAUDE_CODE_MAX_OUTPUT_TOKENS`. No se ha comprobado con inferencia real.

### Pruebas en CPU con respuestas simuladas

`test_cvtask.py` usa un servidor de laboratorio falso y un `claude` falso que edita archivos y emite stream-json como Claude Code. Batería completa: unos 8 minutos.

| Prueba | Resultado |
|---|---|
| Rechazos: carpeta existente, puerto 8080, carpeta en `~/projects`, sin clave, `--resume` ajeno, modelo distinto | Correctos. No se crea nada |
| Ejecución de tres fases con un intento fuera de alcance y otro con un test que falla | Ambos rechazados y aceptados en el segundo intento. Sin `.git` y puntos de recuperación correctos |
| Sondas desde dentro del sandbox | No legibles: `~/strata-poc`, `test_hidden.py`, este repositorio, vision-ad original, `~/.claude`, `~/.ssh`, `~/.claude-code-router`, otra ejecución, el archivo de clave, `base/`, `logs/` y `ckpt/`. Sin conexión a 1.1.1.1:443, 192.168.1.199:8080 ni 127.0.0.1:8080. El laboratorio responde 200. Solo `ANTHROPIC_AUTH_TOKEN` como credencial |
| Interrupción con SIGTERM a mitad de la fase 2 | Sale con 130 en menos de 20 s, sin procesos del sandbox vivos. Se conserva la fase 1 |
| Reanudación tras dejar basura en `work/` | Basura eliminada, fase 1 intacta, fases 2 y 3 completadas |
| Tiempo límite del agente (4 s) | rc 124, fase marcada como abierta, sin procesos vivos |
| Evaluación con un test oculto de prueba | Aciertos, fallos y nombres correctos. Archivos cambiados limitados al alcance. No se puede repetir sobre una evaluación existente |
| Informe | Solo números. Sin la clave, sin el prompt y sin código. La prueba detectó que el motivo de rechazo podía citar una línea del test generado. Corregido: el informe guarda categorías |

Coste de la puerta medido con el `claude` falso: unos 28 s por intento (varias ejecuciones de `./t` con el entorno de vision-ad). Es tiempo de CPU del coordinador. Se mide aparte como `gate_overhead_s` y también existía en el histórico.

### Qué medirá la ventana

- Por intento y fase: tiempo total, tiempo esperando al modelo y tiempo en herramientas (por la hora de llegada de cada línea del stream), tokens de entrada, prefijo reutilizado, salida, contexto máximo y compactaciones.
- Del motor, por fase y a partir de `docker logs -t`: peticiones, tokens de prompt y reutilizados, segundos de prefill, tokens y segundos de generación, y TTFT mediana y máxima. **Los tokens de razonamiento no aparecen en ese registro.** No se cuentan en esta versión.
- RAM, VRAM y swap cada segundo (`monitor.py`), carga del motor, parada y restauración de producción.
- Evaluación en CPU tras restaurar: 49 casos ocultos, tests propios, suite del repositorio, alcance, fuzz diferencial (15 000 casos pow2 y 6 000 mixtos) y geometría de producción. Las salidas brutas quedan en `grade/`, fuera del repositorio.

### Ventana GPU propuesta (autorizada y ejecutada el 31 de diciembre; ver la sección siguiente)

- **Comando:** `bash scripts/basalt-lab/cvtask/window_cvtask.sh --authorised-gpu-window`. Comprobación previa en solo lectura con `DRY_RUN=1`: superada a las 21:40, sin detener nada.
- **Duración estimada:** 40–50 min. Detener producción, unos 5 s. Carga del motor de laboratorio, unos 50 s. Relevo, 34–37 min en el histórico con 0.10.0 más unos 3 min de puertas. Restauración y comprobación, aproximadamente 1 min. La evaluación en CPU va después, con producción ya activa.
- **Criterios de parada:**
  - Límite de 120 min para el relevo.
  - Presión de memoria: `monitor.py` detiene el motor con menos de 700 MiB de VRAM libre o menos de 1200 MiB de RAM durante 5 s.
  - Menos de 50 GB de RAM tras parar producción (el motor guarda unos 49 GB de expertos en RAM).
  - Un segundo fallo del motor (el primero se reinicia una vez y el relevo se reanuda).
  - Ctrl-C del operador.
- **Restauración:** siempre mediante `trap`, también ante error o señal. Arranca `mistral.service` y verifica:
  - respuesta 391;
  - mismo contenedor e imagen;
  - mismo SHA-256 de `basalt_config.json`;
  - 401 sin clave y contexto de 262 144;
  - contenedor de laboratorio eliminado, puerto 18080 cerrado y servicio habilitado.

  El resultado queda en `window.json`.
- **Revisión ciega pendiente:** tras la ventana, una revisión de corrección y mantenibilidad con la rúbrica de `bench-private/cvtask/RUBRIC.md` sobre `vsx/segment.py` y `tests/test_segment.py`, sin decir al revisor la versión ni la ejecución. El evaluador histórico era Opus 5.5 adversarial. Si la revisión la hace otro evaluador, la nota no es directamente comparable con 9 y 9,5.

## Ventana GPU cvtask con Basalt 0.12.0 · 31 de diciembre de 2026, 06:34–06:51

Autorizada por el usuario en el chat ("si, lanza la ventana GPU"). Comprobación previa `DRY_RUN=1` superada a las 06:34:10. Ejecución `~/basalt-cvtask-runs/20261231-063415/` (registros, evaluación e informe fuera del repositorio). Imagen original `basalt:0.12.0`, configuración de producción copiada (contexto 262 144, reserva 2048 MiB), Claude Code 2.1.358 local en el entorno aislado, una sola ejecución.

### Mediciones

- **Producción parada 16 min 54 s** (06:34:15–06:51:09). Parada 1,7 s, carga del laboratorio 44,6 s, relevo 920 s, restauración y comprobación 47,8 s. RAM disponible tras parar producción: 59 701 MiB.
- **Restauración verificada:** respuesta correcta, mismo contenedor (`d881ff218282`), misma imagen, mismo SHA-256 de configuración, 401 sin clave, contexto 262 144, laboratorio eliminado, puerto 18080 cerrado, servicio habilitado. Sin reinicios del motor. Motivo de fin: `finished`.
- **Relevo: 886,9 s (14,8 min)** para las seis fases, **6 de 6 aceptadas al primer intento**, sin trabajo pendiente ni compactaciones. Tiempo de agente 690,9 s, de los que unos 580 s esperando al modelo y unos 19 s en herramientas. Las puertas entre fases suman unos 180 s.
- **Calidad automática:** ocultos **49/49**; tests propios 83/83; solo cambió `PROGRESS.md`, `tests/test_segment.py` y `vsx/segment.py`; fuzz diferencial 15 000 pow2 y 6 000 mixtos sin discrepancias; geometría de producción y RSS correctas.
- **Suite del repositorio:** 154 pasan, 2 omitidos y 7 fallan. Los 7 son `tests/test_canvas_determinism.py` con `FileNotFoundError` porque el entorno aislado del evaluador no monta el conjunto MVTec AD 2 de `/data/vis-sandbox`. No dependen del cambio del agente. Para la próxima evaluación conviene montar ese directorio en solo lectura o excluir ese archivo de forma explícita.
- **Motor, por fase:**

| Fase | Peticiones | Tokens de prompt | Reutilizados | Prefill s | Tokens generados | Generación s | t/s | TTFT mediana / máx. s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| s1 | 22 | 1 037 559 | 987 090 | 40,8 | 11 213 | 101,6 | 110,4 | 0,3 / 15,7 |
| s2 | 11 | 489 305 | 457 282 | 25,6 | 14 574 | 122,6 | 118,9 | 0,9 / 6,6 |
| s3 | 8 | 324 050 | 299 014 | 18,6 | 8 097 | 69,6 | 116,3 | 0,7 / 6,6 |
| s4 | 10 | 392 371 | 361 260 | 24,5 | 9 163 | 79,5 | 115,3 | 2,35 / 6,5 |
| s5 | 11 | 463 427 | 428 491 | 26,6 | 9 521 | 81,5 | 116,8 | 1,7 / 6,5 |
| s6 | 8 | 320 226 | 282 411 | 26,6 | 6 118 | 51,3 | 119,3 | 3,35 / 7,7 |
| **Total** | **70** | **3 026 938** | **2 815 548 (93 %)** | **162,7** | **58 686** | **506,1** | **116** | |

- **Memoria:** VRAM usada máx. 13 943 MiB (mínimo libre 1962 MiB), RAM disponible mínima 7336 MiB, swap 0, memoria anónima del motor 49 012 MiB.

### Estimaciones e hipótesis (no medidas)

- **Frente al histórico con 0.10.0** (49/49 en 33,6 y 36,9 min): unas 2,3–2,5 veces más rápido. Es una sola ejecución frente a dos, con otro lanzador (aislado, sin Git) y otra versión de Claude Code; tómese como orden de magnitud, no como A/B.
- **Dónde va el tiempo:** la generación (506 s) es el 73 % del tiempo de modelo y el prefill (163 s) el 23 %, con 93 % del prompt reutilizado. La palanca principal sigue siendo la generación; la reutilización de prefijos ya funciona. Los tokens de razonamiento no aparecen en el registro del motor y no se pueden separar de la salida.
- Las puertas (~30 s por fase, sobre todo `./t`) son ya el 20 % del relevo.

### Revisión ciega · 31 de diciembre de 2026

Autorizada por el usuario. Subagente nuevo de Claude Code (Opus 5.5, el mismo tipo de evaluador que el histórico) sobre una carpeta anónima con SPEC.md, RUBRIC.md, `vsx/` y `tests/test_segment.py`, sin indicar versión ni ejecución y con prohibición de leer ejecuciones, revisiones previas, la referencia o este repositorio.

- **Veredicto: ocultos 49/49, tests propios 83/83, nota 10/10** (B1 0, B2 0, B3 0, B4 0, B5 0). Histórico con 0.10.0: 9 y 9,5.
- B1: oráculo propio escrito desde la especificación; todas las pruebas adversariales de la rúbrica (G=5/T=35, `tile_idx` grandes y no contiguos, `int64`, lienzo 1×1, teselas sin solape, 1e300/1e-300) más 20 casos aleatorios coinciden exactamente; el resultado no depende del orden de las teselas.
- B2: lienzo de producción (30 teselas) en 1,3–3,0 s con 388–752 MB de pico, muy por debajo de 30 s y 2 GB.
- B3: 26 validaciones adicionales lanzan `ValueError`; tipos de salida y entradas sin modificar correctos.
- Observaciones sin penalización: cada mapa de tesela se calcula dos veces (fusión y procedencia); docstrings escuetos; un `tile_idx` negativo se rechaza aunque la especificación no lo pide.
- **Diferencia con el evaluador histórico:** el revisor no tuvo la suite completa del repositorio ni `git status` (el alcance lo comprobó `grade.sh`: solo cambiaron los tres archivos permitidos). Mismo tipo de modelo y misma rúbrica, pero otra sesión: comparabilidad razonable, no exacta.

### Pendiente
- Repetir la ejecución para tener varianza antes de sacar conclusiones de tiempo.
- Ajustar el evaluador para la suite del repositorio (montar `/data/vis-sandbox` en solo lectura).

## Revisión de Codex del commit 05e5890 · 31 de diciembre de 2026

**Referencia válida para esta ejecución.** Se cotejaron report.json, grade/grade.json, logs/coord.tsv y los archivos window.json y samples.csv de la ejecución 20261231-063415. Se confirman seis fases sin reintentos, 49/49 ocultos, 83/83 propios, 21 000 casos diferenciales sin discrepancias y restauración según los registros. El 10/10 es la valoración ciega comunicada por Claude Code. No se repitió la revisión subjetiva. Los 886,9 s corresponden al relevo, sin incluir la evaluación externa posterior.

**Suite resuelta para esta entrega.** El XML original recogía 163 pruebas. Codex volvió a ejecutar la suite completa en CPU sobre work de la misma ejecución, con Bubblewrap sin red, sin GPU, HOME temporal, directorio de trabajo y entorno vision-ad de solo lectura y solo los dos subdirectorios mvtec_ad y mvtec_ad2 de /data/vis-sandbox/datasets montados en sus rutas originales de solo lectura. OMP_NUM_THREADS y OPENBLAS_NUM_THREADS a 1, PYTHONDONTWRITEBYTECODE=1 y MPLBACKEND=Agg. El comando python -m pytest -q -p no:cacheprovider --tb=no -r f tests terminó al 100 % con código 0, sin fallos ni omisiones. Los siete fallos y dos omisiones no se reprodujeron. Se conservó intacto el informe original.

**Corrección de denominadores.** Los 506,1 s de generación y 162,7 s de prefill representan el 75,7 % y 24,3 % de su suma (668,8 s), o el 57,1 % y 18,3 % del relevo. Los 690,9 s son tiempo del agente. Los 580,6 s estimados por runstats.py usan otros límites y no se suman a los tiempos del servidor. Los 179,9 s de sobrecoste entre agente y fase son un residual, sin desglose medido por comando. Cuatro de 921 muestras tuvieron menos de 2048 MiB libres, mínimo 1962. La reserva configurada no garantiza un mínimo físico continuo.

**Orden recomendado antes de v4.**

1. Aislar el control automático. En scripts/basalt-lab/cvtask/run_cvtask.sh, sandbox_args protege al agente, pero tests y ntests invocan ./t desde el coordinador fuera de Bubblewrap. Incluso la recolección importa código generado. Ejecutar ambas en un entorno sin red, credenciales ni datos de evaluación privados y con un lanzador fiable externo al directorio editable. En grade.sh montar solo los dos conjuntos anteriores para la suite que los necesita. Probar en CPU el aislamiento y los errores antes de otra ventana.
2. Cronometrar por separado pytest, recolección, ledger y alcance. El lanzador actual llama a ntests al inicio, en gate y en rec. Evitar llamadas redundantes tras comprobar equivalencia sin reducir cobertura. Registrar todo cambio de protocolo.
3. Tras autorización, obtener dos repeticiones independientes de la referencia automática, con directorios nuevos, mismo modelo, reserva, contexto y plan. Separar tiempo de agente, relevo y evaluación final. Si cambia el protocolo, identificar la serie nueva y evitar mezclar totales. Exigir 49/49, suite completa y fuzz sin discrepancias. Publicar mediana y rango, RAM, VRAM y estabilidad.
4. Si la calidad se sostiene, priorizar una tarea distinta de varios módulos o long24 para buscar fallos que cvtask ya no discrimina. Comparar después 17/3 con automático si generación sigue dominando. Mantener v3 desactivada. No se ha iniciado otra ventana GPU.

## Fase 4A · 31 de diciembre de 2026 · aislamiento y evaluación en CPU

**Alcance.** Autorización para la fase 4A. Sin nuevas llamadas de inferencia, pruebas GPU, paradas, cambios en producción ni modificaciones de la ejecución de Claude Code. Se emplearon copias temporales y servidor y agente simulados para el ensayo del lanzador. No hay autorización para 4B.

### Cambios del laboratorio

En [cvtask](scripts/basalt-lab/cvtask/README.md), con instrucciones de reproducción:

- [validation.sh](scripts/basalt-lab/cvtask/validation.sh) ejecuta pytest con el intérprete externo del entorno vision-ad en Bubblewrap, red aislada, entorno limpio, /tmp privado, sin GPU ni socket del modelo y con el código de pruebas en solo lectura. El coordinador deja de ejecutar el archivo editable ./t en el host, también durante la recolección y al preparar reintentos. El agente conserva ./t dentro de su propio entorno. Se usa Python en modo aislado para las utilidades del host.
- La recolección cuenta la suite completa sin montar datos. Solo la invocación separada de test_canvas_determinism.py y test_mvtec_io.py monta en lectura mvtec_ad y mvtec_ad2. No se monta el resto de /data/vis-sandbox. La comprobación previa del lanzador y de la ventana rechaza conjuntos ausentes antes de detener el servicio. grade.sh mantiene separados los casos ocultos, propios, generales y diferenciales. Cada invocación de pytest del evaluador escribe un solo XML de JUnit. El total de suite combina los dos grupos sin añadir otra vez los 83 casos propios.
- [scope.py](scripts/basalt-lab/cvtask/scope.py) coteja por ruta y SHA-256 sin depender del orden del manifiesto. En la primera copia, diff notificó cambios falsos por el orden de clasificación. La comprobación individual solo encontró PROGRESS.md, tests/test_segment.py y vsx/segment.py. Se rechazan enlaces y entradas especiales. Una edición fuera del alcance bloquea la prueba con datos. Un error del agente o de recolección rechaza el intento.
- logs/checks.tsv separa recolección previa y posterior, pytest general, datos, alcance y comprobación de tests pendientes. report.py agrega segundos, llamadas y errores por operación. La recolección inicial precede al cronómetro de fase. El tiempo de comprobación ya está incluido, total o parcialmente, en el tiempo del relevo. No sumarlo de nuevo. Se reutilizan el recuento para registrar el intento y la salida de errores para reintentar. No se transmite al agente el detalle de fallos con MVTec.
- Una prueba de interrupción reveló que tsline.py abre en exclusiva el registro y, al reanudar, chocaba con el nombre anterior. El primer intento tras reanudar falló con código 120 y requirió reintento. El lanzador ahora utiliza un sufijo .resumeN y una configuración nueva, preservando el registro parcial y el último punto de recuperación.

### Resultados de 4A y continuidad

**Reevaluación CPU de la misma entrega, sin una generación nueva.** [Resumen numérico](scripts/basalt-lab/results/2026-12-31/cvtask-4a.json) de la copia de 20261231-063415. Se conservaron los datos de la ejecución original fuera del repositorio. Duraciones de esta comprobación local con otras pruebas de CPU concurrentes, sin inferir aceleración.

| Comprobación | Resultado | Tiempo |
|---|---|---:|
| Ocultos | 49/49 | 8,7 s |
| Propios | 83/83 | 7,4 s |
| Suite del repositorio, incluidos los propios | 152 generales + 11 en el grupo MVTec, 163/163 sin omisiones | 30,7 s |
| Diferenciales, geometría y RSS | 15 000 pow2 y 6000 mixtos, cero discrepancias, ambos controles de producción con salida 0 | 150,6 s |

**Validación del lanzador.** Desde scripts/basalt-lab/cvtask ejecutar `python3 -B -m unittest -v test_validation test_cvtask` en el equipo con permisos para Bubblewrap. Cuatro comprobaciones de aislamiento y errores y cuatro de integración con servidor y agente simulados pasaron contando las repeticiones individuales. La primera serie de integración tuvo un error de sintaxis al editar el script durante su ejecución. Se repitió la prueba completa de integración sin editar el archivo en uso y pasó, incluidos dos rechazos esperados y su recuperación. Se repitió además la prueba de interrupción con la corrección del registro y se comprobó que la fase 2 se completó al primer intento, sin repetir la 1. También se verificaron la sintaxis de Bash y Python y git diff --check.

**Medición exploratoria.** En el ensayo simulado de tres fases con cinco intentos, las cuatro llamadas con MVTec sumaron 83,682 s (20,92 s por llamada), las cinco generales 23,322 s y las ocho recolecciones 29,369 s. Un intento fuera de alcance no recibió datos y uno falló intencionadamente en pytest. No comparar esos tiempos directamente con las seis fases de Claude Code. Mantener todos los controles. Cualquier ensayo posterior de reutilización de resultados debe garantizar que las dependencias, la configuración, los datos y el código evaluado no han variado.

**4B pendiente de autorización.** Medir dos repeticiones nuevas con la misma versión del lanzador 4A y el motor de producción sin modificar. Usar directorios nuevos, comprobar restauración entre ventanas y comparar por separado tiempos de motor, agente, validación y evaluación externa. La referencia de 14,8 min utilizó el protocolo anterior. No mezclar sus tiempos con la nueva serie para estimar la varianza. Mantener los límites de calidad y revisar especialmente el mínimo libre de VRAM.

## Fase 4B · Dos ventanas de cvtask · 31 de diciembre de 2026

**Diseño.** Dos ejecuciones independientes del protocolo 4A en `353d713`, con autorización para ambas interrupciones. Mismas fuentes y manifiesto inicial verificados byte a byte, mismo plan V2, directorios y procesos nuevos. Claude Code local, Basalt 0.12.0, Mistral 5 Nano MXFP4 con pesos de solo lectura, contexto 262 144, reserva 2048 MiB y políticas automáticas. Límite de 45 minutos para la ejecución de cada relevo, aparte de arranque, restauración y evaluación CPU. Se comprobó que producción estaba libre antes de parar. Se esperó a terminar la primera evaluación antes de abrir la segunda ventana.

[Informe numérico](scripts/basalt-lab/results/2026-12-31/cvtask-4b.json) y [reproducción del análisis](scripts/basalt-lab/cvtask/README.md). En el equipo, cada identificador corresponde a un directorio bajo `~/basalt-cvtask-runs/` y otro con sufijo `.window`. Se conservaron localmente los originales privados. El informe exporta métricas y huellas, sin transcripciones, soluciones ni material oculto.

| Medición | 20261231-075007 | 20261231-083911 |
|---|---:|---:|
| Ventana local hasta restauración verificada (CET) | 07:50:07–08:36:41 | 08:39:11–09:05:57 |
| Indisponibilidad hasta verificación | 2794 s | 1606 s |
| Carga del laboratorio / restauración | 45,6 / 46,8 s | 44,5 / 47,2 s |
| Relevo completo del supervisor, incluida preparación | 2700,1 s, límite | 1511,8 s, finalizado |
| Fases aceptadas | 2/6 | 6/6 al primer intento |
| Trabajadores elegidos automáticamente | 17 | 26 |
| Peticiones con cierre / canceladas | 76 / 26 | 85 / 6 |
| Tokens de servidor / en peticiones canceladas | 262 463 / 106 132 | 122 314 / 29 046 |
| Tiempo estimado de generación en canceladas | 882,8 s | 246,1 s |
| Tiempo de agente en la fase 2 | 1965,8 + 306,9 s | 700,2 s |
| Ocultos / propios / suite incluidos propios | 49/49 · 47/47 · 127/127 | 49/49 · 98/98 · 178/178 |
| Diferenciales pow2 + mixtos / discrepancias | 15 000 + 6000 / 0 | 15 000 + 6000 / 0 |
| Geometría y RSS / evaluación CPU externa | OK / 136,7 s | OK / 153,3 s |
| Prefill / generación estimada | 151,9 / 2306,1 s | 175,4 / 1084,6 s |
| Generación ponderada incluidas cancelaciones | 113,81 t/s | 112,77 t/s |
| Reutilización de tokens de entrada | 95,58 % | 95,27 % |
| Comprobaciones automáticas dentro del relevo | 113,166 s | 193,445 s |
| Copias iniciales de expertos | 2204 | 2378 |
| VRAM libre mínima / muestras bajo 2048 MiB | 1001 MiB · 5/2610 | 383 MiB · 7/1481 |
| RAM disponible mínima / swap máxima en MiB | 7150 / 0 | 6711 / 0 |

**Interpretación.** En la primera ventana la fase 2 tuvo una compactación, diez eventos de reintento API y un resultado de error con ECONNRESET. Pasó en el segundo intento. El límite interrumpió el segundo intento de la fase 3. La copia evaluada incluye cambios sin aceptar (273 líneas en segment.py frente a 260 en el punto de control 2). Los aciertos funcionales de esa copia no certifican la entrega del plan. De 26 cancelaciones, 22 se asignan a la fase 2 y cuatro quedan fuera de fases cerradas. No se cuenta una petición sin línea final. El tiempo de agente de una fase interrumpida no se puede reconstruir solo con coord.tsv.

En la segunda ventana, 1508,2 s desde el inicio cronometrado de la fase 1 hasta cerrar la 6, 1316,5 s de agente y 193,445 s de controles contando también la primera recolección previa al cronómetro. De esos controles, 112,356 s corresponden a MVTec, 40,590 s a pruebas generales y 39,692 s a las dos series de recolecciones. Las seis cancelaciones y dos reintentos API ocurrieron en la fase 2. Los 93 268 tokens declarados por el cliente coinciden con la suma de las 79 peticiones con fin normal. Las canceladas representan el 23,7 % de los tokens del servidor. Los tiempos de generación se estiman con tokens divididos por tasas impresas y redondeadas. Están incluidos en los tiempos del agente. Los 246 s asociados a cancelaciones no son un ahorro garantizado. Desde la parada hasta el fin de la evaluación transcurrieron unos 29,3 minutos, con producción ya restaurada durante la evaluación.

**Límites.** Una entrega completa de dos impide estimar dispersión de entregas completas. Se deja spread en null. Mantener aparte los 14,8 minutos y el 10/10 ciego del protocolo anterior. Falta revisión ciega de la nueva entrega. No se acredita 9,5/10 ni 135–150 t/s. La selección automática de trabajadores y las capacidades iniciales difirieron. No atribuir el resultado a un ajuste concreto. En la segunda ventana hubo tres muestras bajo 700 MiB, máximo dos consecutivas. El monitor exige cinco consecutivas con VRAM bajo 700 MiB o RAM disponible bajo 1200 MiB. No hubo parada por presión ni reinicios del motor. El mínimo físico merece seguimiento incluso con la reserva intacta.

**Restauración.** En ambas ventanas se verificaron respuesta, autenticación, contexto, mismo contenedor, imagen y configuración, servicio habilitado, laboratorio retirado y puerto cerrado. Claves temporales truncadas. Comprobación adicional del servicio activo y listo en 8080 tras la segunda. Sin cambios persistentes en producción. Ambas autorizaciones agotadas.

### Defecto del relé y continuación

En el código de Basalt, serve/service_core.py, done_line (126–151), agrupa cancelaciones bajo end=cancelled. No especifica quién cerró la conexión. En scripts/basalt-lab/cvtask/fwd.py, el extremo unix-to-tcp conservaba el timeout de conexión de 10 s en recv y sendall. pipe captura OSError y cierra ambos sentidos. La primera serie mostró varias generaciones de unos 10 s con la misma longitud de entrada. Los registros no miden intervalos entre bytes y no prueban una causa única.

**Prueba CPU.** test_fwd.py devolvió EOF en el primer byte tras 11 s con el original. Una copia temporal y después el archivo corregido superaron dos pausas de 11 s y el cierre. Se aplicó settimeout(None) tras conectar solo después de ambas ventanas. Se conservan el límite de conexión y los plazos del agente y supervisor. Tres pruebas del exportador verifican entradas, datos parciales y filtrado. Instrucciones en el README del laboratorio.

**Prioridades para 4C.**

1. Estabilidad del transporte. Beneficio potencial alto, dificultad baja, defecto reproducido, impacto GPU pendiente. Instrumentar en CPU los cierres por extremo, errores y pausas máximas sin contenido. Probar desconexión y expiración del plazo global. Después, con autorización nueva, repetir desde cero con el relé corregido. Comparar entregas completas, reintentos y coste de fase 2.
2. Revisar a ciegas la entrega completa de 08:39 con la misma rúbrica y sin métricas de rendimiento. Mantener 49/49, suite completa y diferenciales. Evaluar además la fluidez del escritorio y correlacionar picos de VRAM con las solicitudes antes de estudiar capacidad. Riesgo alto si se reduce margen.
3. Controles CPU. Beneficio acotado y medido, riesgo de ocultar regresiones. Perfilar MVTec y recolecciones sin omitir pruebas. Aplazar cambios de perfiles, hilos y especulación hasta disponer de una referencia estable.

## Fase 4C · Transporte y repetibilidad · 31 de diciembre de 2026

**Protocolo.** Dos ventanas autorizadas explícitamente. Base 19dcd0e, con la corrección del relé, más la instrumentación de este cambio. Mismo plan V2 de cvtask, agentes locales, copia nueva por ventana, 45 min de relevo por supervisor, motor de producción sin modificaciones, pesos de solo lectura y políticas automáticas. Se mantuvieron los 262 144 tokens de contexto y los 2048 MiB de reserva. Preflight en seco antes de cada parada, evaluación externa en CPU tras restaurar y segunda ventana solo tras terminar la primera evaluación. Las mediciones de 4B se mantienen separadas.

**Hipótesis de transporte.** En Basalt 0.12.0, serve/service_core.py:38–39 fija QUEUE_BEAT_S y KEEPALIVE_S en 10 s. En serve/service.py:494 y serve/service_raw.py:161 el motor puede emitir un aviso al alcanzar ese intervalo sin salida. El antiguo límite de lectura del relé era también de 10 s. La latencia de planificación puede bastar para que venza antes del aviso. No se registraron los bytes ni se clasificaron las señales. Una pausa de esta duración es compatible con el mecanismo.

Se instrumentó el extremo de host en fwd.py y run_cvtask.sh. Cada conexión cerrada informa del primer cierre observado, operación, errno, demora hasta la primera lectura TCP y pausa máxima entre lecturas con datos. Un EOF no prueba por sí solo el éxito y una conexión de sondeo puede terminar sin respuesta. El reloj incluye las escrituras hacia el cliente. El recuento excluye conexiones aún abiertas al terminar el proceso. Se cruzó con done_line del servidor y los eventos del cliente. El nuevo transport.py se integra en pair.py. El informe de 4B se regeneró idéntico byte a byte.

**Revisión local de la entrega 4B de 08:39.** Se barajaron tres copias de implementación y pruebas sin rutas originales ni métricas adjuntas. Se fijó la valoración preliminar antes de abrir la correspondencia y se contrastó después con los resultados externos. Codex ya conocía el historial, por lo que el cegamiento es parcial. No es otra revisión independiente de Opus. A la entrega de 08:39 le asigno **10/10 local** con la rúbrica privada. A, 49/49 y 98/98 propios. B1, sin discrepancias adicionales en teselas sin solapamiento, orden invertido, índices dispersos y con signo, mapas int64, celda impar, lienzo de un píxel y magnitudes extremas. B2, float64 y suavizado previo a la fusión, máximo observado de 2,07 s por prueba de geometría y 903 MiB en los controles. B3, firmas, validación y tipos acordes. B4, preparación y fusión compartidas, limitación de resolución documentada, procedencia por tesela y orden explícito. B5, valores calculados de forma independiente, validación y uniones con geometría real. No se trasladó la nota a 4C.

### Resultados de 4C

[Informe agregado](scripts/basalt-lab/results/2026-12-31/cvtask-4c.json) y [procedimiento](scripts/basalt-lab/cvtask/README.md). Originales privados bajo ~/basalt-cvtask-runs/ en el directorio de cada identificador y su hermano con sufijo .window. Manifiestos iniciales idénticos entre ambas ventanas.

| Medición | 20261231-094520 | 20261231-101359 |
|---|---:|---:|
| Parada hasta verificación (CET) | 09:45:20–10:11:01 | 10:13:59–10:31:53 |
| Indisponibilidad hasta verificación | 1541 s | 1074 s |
| Carga / restauración | 45,6 / 47,2 s | 44,6 / 47,0 s |
| Relevo con preparación | 1446,4 s | 980,4 s |
| Primer cronómetro hasta cierre de fase 6 | 1442,7 s | 976,8 s |
| Fases al primer intento | 6/6 | 6/6 |
| Agente total / fase 2 | 1253,9 / 335,4 s | 792,2 / 199,7 s |
| Comprobaciones durante el relevo | 190,711 s | 186,321 s |
| Evaluación externa CPU con producción activa | 164,9 s | 181,3 s |
| Parada hasta terminar evaluación, aprox. | 28,4 min | 20,9 min |
| Peticiones normales / canceladas / reintentos API | 86 / 0 / 0 | 71 / 0 / 0 |
| Llamadas de herramientas / errores registrados | 107 / 5 | 99 / 1 |
| Conexiones cerradas / con pausa mayor de 10 s | 92 / 4 | 77 / 1 |
| Pausa máxima entre lecturas | 10 016 ms | 10 014 ms |
| Tokens de salida de servidor y cliente | 114 414 | 69 820 |
| Generación ponderada / duración estimada | 113,66 t/s · 1006,6 s | 117,96 t/s · 591,9 s |
| Prefill / reutilización de entrada | 181,2 s · 94,77 % | 175,0 s · 93,18 % |
| Trabajadores / copias de expertos iniciales | 17 / 2204 | 17 / 2378 |
| VRAM libre mínima / muestras bajo 2048 MiB | 2121 MiB · 0/1422 | 2172 MiB · 0/978 |
| RAM disponible mínima / swap máxima en MiB | 6901 / 0 | 7111 / 0 |
| Ocultos / propios / suite incluidos propios | 49/49 · 110/110 · 190/190 | 49/49 · 83/83 · 163/163 |
| Diferenciales pow2 + mixtos / discrepancias | 15 000 + 6000 / 0 | 15 000 + 6000 / 0 |
| Geometría, máximo por caso / máximo RSS observado | 3,05 s / 844 MiB | 3,28 s / 844 MiB |

**Diagnóstico.** En 4B hubo 26 y 6 cancelaciones con una entrega completa de dos. En 4C ambas terminaron con cero cancelaciones, compactaciones, reinicios y errores del relé. Seis cierres por cliente sin respuesta por ejecución son compatibles con sondeos. Las demás conexiones acabaron en EOF observado desde el motor. Cinco conexiones superaron el antiguo límite entre lecturas. El resultado respalda conservar el relé corregido. No demuestra qué causó cada cancelación anterior ni cuantifica un ahorro causal. Las muestras de memoria no captan picos entre lecturas y no se midió la fluidez interactiva del escritorio.

La mediana descriptiva de fase 1 a 6 fue 1209,75 s (20,16 min), con solo dos observaciones. De los 465,9 s de diferencia, 414,7 s corresponden a tiempo estimado de generación. La segunda produjo 44 594 tokens menos. Las tres funciones públicas aparecieron ya en el primer punto de control de la primera ejecución. En la segunda aparecieron en los pasos 1, 2 y 3 según el plan. El control de alcance verifica archivos, sin imponer el orden semántico. Un adelanto puede provocar trabajo duplicado. La carga, el número de pruebas propias y las copias iniciales variaron. No inferir una mejora del motor ni extrapolar a otras tareas. No se alcanzaron 135–150 t/s.

**Revisión local de 4C.** Las dos entregas se inspeccionaron en orden aleatorio con etiquetas anónimas. Mismas limitaciones de cegamiento. Ambas superaron los casos adicionales de la rúbrica. B2–B5 sin deducciones observadas, con operaciones float64, componentes de ocho vecinos, procedencia propia, geometría real y expectativas independientes. La implementación recalcula los mapas para la procedencia. En B1 aparece una ambigüedad. La especificación admite teselas manuales y exige identificadores únicos. El plan V2 pide enteros sin fijar límite inferior para el identificador. Ambas entregas imponen mínimo cero y rechazan TileOrigin(-7, 0, 0) en un lienzo de un píxel. La entrega 4B lo admite. Los planes producidos por plan_tiles siempre usan índices desde cero. Como criterio conservador, si se consideran válidos todos los enteros únicos, descuento un punto en B1 y estimo **9/10 local en ambas**. Si solo se admiten índices no negativos, no aplicaría esa deducción. No dar por acreditado el objetivo 9,5/10. Conservar la sonda separada del evaluador oficial y resolver el contrato antes de la siguiente serie. La comparación histórica de notas usa otros revisores.

**Coste de validación.** Las seis comprobaciones con datos sumaron 109,583 y 110,313 s. Las generales sumaron 41,432 y 36,412 s. Las recolecciones antes y después sumaron 38,894 y 38,799 s. En los XML de la evaluación final, test_canvas_determinism acumuló 17,891 y 17,912 s frente a 0,012 y 0,013 s en test_mvtec_io. Son tiempos de casos de esa evaluación, no mediciones separadas en cada paso. No se omitió ninguna prueba.

**Validación del laboratorio.** Diez pruebas CPU pasaron juntas en 70,861 s, incluidas dos pausas de 11 s, desconexión del cliente, plazo global con limpieza del agente simulado, plazo individual, filtrado del informe y clasificación de intervalos. Las sondas de revisión se repitieron sobre copias aisladas de las tres entregas. Comparación byte a byte de los dos informes regenerados de 4B y 4C con sus respectivos originales.

**Operación.** Ambas restauraciones verificaron respuesta, autenticación, mismo contenedor, imagen y configuración, contexto, servicio habilitado, laboratorio retirado y puerto cerrado. Claves efímeras truncadas. Comprobación adicional del servicio activo y listo en 8080 tras la segunda. Las dos autorizaciones están consumidas. Sin cambios persistentes de producción.

### Siguiente fase propuesta · 4D

1. Calidad y reproducibilidad, prioridad alta y coste bajo. Aclarar el dominio de identificadores en la especificación de una serie nueva y solicitar una revisión independiente. Separar protocolos y no entrenar ni ajustar prompts con los ocultos. Medir desviaciones del plan por punto de control.
2. Tiempo de entrega, potencial alto con evidencia de variación. Comparar un reparto de tareas con responsabilidades explícitas frente al plan actual en tareas independientes. Conservar el razonamiento, todos los controles y la evaluación final. Mantener el relé corregido. Medir volumen total y tiempo hasta la solución correcta.
3. CPU, beneficio acotado y riesgo de validación. Perfilar la construcción del lienzo en una copia aislada. Antes de reutilizar resultados, demostrar igualdad de entradas y dependencias y que se mantiene la comprobación de determinismo. Conservar las seis ejecuciones mientras tanto.
4. Motor, evidencia insuficiente. Mantener Basalt 0.12.0 sin ajustes en producción. Para estudiar rendimiento puro, controlar copias por capa, entradas y salida generada. Solicitar nueva autorización antes de cualquier ventana GPU.

## Fase 4D · Contrato de identificadores y reparto de tareas · 31 de diciembre de 2026

**Diseño.** Código de 4D preparado por Codex, revisado y ejecutado por Claude Code. Cuatro ventanas autorizadas por el usuario, en orden control, reparto, reparto, control, lanzadas con [series4d.sh](scripts/basalt-lab/cvtask/series4d.sh) desde una copia congelada del laboratorio (`~/basalt-cvtask-runs/harness-4d/`, con SHA-256 comprobado antes y después). Ambas variantes reciben la misma especificación, ampliada con el contrato de `tile_idx` (entero único con signo, sin booleanos). `owners` añade además qué función corresponde a cada fase. Motor, plan V2, contexto y reserva sin cambios. Límite de 45 min por relevo. Antes de empezar pasaron las 18 pruebas del laboratorio.

### Mediciones

[Informe agregado](scripts/basalt-lab/results/2026-12-31/cvtask-4d.json). Manifiestos iniciales idénticos en las cuatro.

| Medición | 114339 · control | 120245 · reparto | 122359 · reparto | 124901 · control |
|---|---:|---:|---:|---:|
| Relevo | 874,6 s | 1031,4 s | 1256,1 s | 1126,5 s |
| Agente | 698,5 s | 856,8 s | 1079,7 s | 946,5 s |
| Tokens generados | 59 027 | 75 824 | 100 648 | 82 970 |
| Generación ponderada | 117,6 t/s | 116,1 t/s | 116,1 t/s | 117,2 t/s |
| Prefill | 157,0 s | 159,0 s | 162,5 s | 191,0 s |
| Comprobaciones | 178,0 s | 176,3 s | 178,1 s | 181,7 s |
| Fase más larga (agente) | s2, 142 s | s4, 203 s | s4, 332 s | s3, 365 s |
| Ocultos / propios / suite | 49 · 89 · 169 | 49 · 97 · 177 | 49 · 109 · 189 | 49 · 101 · 181 |
| Diferenciales / discrepancias | 21 000 / 0 | 21 000 / 0 | 21 000 / 0 | 21 000 / 0 |
| Identificadores con signo | 144/144 | 144/144 | 144/144 | 144/144 |
| VRAM libre mínima / muestras bajo 2048 MiB | 1743 · 5/882 | 1998 · 4/1027 | 2101 · 0/1240 | 2050 · 0/1119 |
| Indisponibilidad | 974 s | 1129 s | 1355 s | 1227 s |

- Las 24 fases se aceptaron al primer intento, sin cancelaciones, reintentos API, compactaciones, reinicios ni swap. Indisponibilidad acumulada, 78 min.
- Producción restaurada y verificada tras cada ventana. Al final, servicio activo, mismo contenedor y laboratorio retirado. **Las cuatro autorizaciones están consumidas.**
- Media del relevo, control 1000,6 s y reparto 1143,8 s, con rangos solapados.
- En las cuatro, `upsample_map`, `fuse_tiles` y `segment_view` aparecieron en las fases 1, 2 y 3 previstas. El adelanto de trabajo visto en una ejecución de 4C no se repitió en ningún control.

### Interpretación

- **El contrato funciona.** Las cuatro entregas aceptan y ordenan identificadores con signo. Dos de 4C y la de las 06:34 los rechazaban. Conservarlo en series nuevas.
- **El reparto no muestra ventaja.** Fue un 14 % más lento de media, pero con dos ejecuciones por variante la diferencia no se distingue de la variación normal. Tampoco hubo adelantos que corregir. Se descarta por falta de beneficio, sin afirmar que perjudique.
- **El tiempo sigue a los tokens generados.** En las seis entregas de 4C y 4D, relevo ≈ 280 s + 10 ms por token (r = 0,996). La relación es en parte mecánica, porque la generación forma parte del relevo. El exceso se concentra en una fase por ejecución, distinta cada vez.

### Coste de test_canvas_determinism, medido en CPU

- El perfil atribuye 12,8 s de unos 18 s a 92 lecturas de imagen (`imread`). Reutilizar en memoria hasta 64 imágenes redujo la prueba de 18,4 a 11,8 s, con salida idéntica y 73 MB más de pico (dos medidas por variante, alternadas).
- Extrapolado a seis llamadas, unos 40 s por relevo, en torno al 4 %. Es una estimación. No se ha aplicado, porque la caché sustituye en memoria una función del código sometido a prueba. Las seis comprobaciones siguen completas.

### Revisión ciega independiente de 4C

Subagente nuevo, mismas rúbrica y reglas de anonimato, dos entregas en orden aleatorio, sin métricas. **Ambas, 10/10 con la especificación original y 9/10 con el contrato aclarado.** Único defecto puntuado, rechazar `tile_idx` negativos. Considera que la especificación original lo dejaba abierto, en línea con Codex. 250 escenas aleatorias por entrega coincidieron con su oráculo. De 16 fallos introducidos a propósito, las pruebas propias de cada entrega detectaron 11. Se escaparon la procedencia sin suavizado, sigma ignorada en la fusión, el orden x0 antes que y0, la conversión a float32 y los identificadores negativos. La sesión se ejecutó con Opus 5.6, no con el Opus 5.5 histórico, así que las notas no son estrictamente comparables. **Las cuatro entregas de 4D no tienen revisión de calidad.** No se les asigna nota.

La entrega de las 06:34, con 10/10 anterior, también rechaza identificadores negativos. Su revisor lo anotó sin descuento.

### Siguiente fase propuesta · 4E

1. Revisión ciega de las entregas de 4D con el contrato incluido, sin GPU.
2. Cambiar de tarea. cvtask ya no discrimina en corrección, con ocho entregas completas y 49/49 en todas. Preparar en CPU una tarea de varios módulos, con pruebas ocultas nuevas.
3. Mantener motor y configuración. Cualquier ventana GPU requiere autorización nueva.

## Fase 4E · Revisión y nuevo benchmark en CPU · 31 de diciembre de 2026

**Alcance.** Base 28cba87. Ninguna inferencia, consulta a la GPU, ventana, reinicio, cambio de contenedor ni ajuste de producción. Ejecuciones locales de baja prioridad en CPU con Bubblewrap y sin dispositivos GPU. No se modificaron las entregas de 4D, vision-ad ni las baterías originales. Los recursos y pruebas privadas siguen fuera del repositorio compartido.

### Revisión de 4D

[Resultados](scripts/basalt-lab/results/2026-12-31/cvtask-4e.json) y [reproducción](scripts/basalt-lab/cvtask/README.md). Se prepararon cuatro copias con etiquetas aleatorias y se separó su correspondencia hasta inspeccionar el código y ejecutar las pruebas. **Cegamiento parcial** porque el mismo asistente había visto los resultados y parte del código durante la revisión de avance. El oráculo es una implementación distinta. Sigue pendiente una revisión independiente por otra persona o sesión sin ese contexto.

| Ejecución | Ocultos previos | Propios previos | Escenas adicionales | Fallos detectados por pruebas propias | Máximo de geometría / RSS |
|---|---:|---:|---:|---|---:|
| 114339 | 49/49 | 89/89 | 500/500 | Suavizado y precisión | 3,05 s / 844 MiB |
| 120245 | 49/49 | 97/97 | 500/500 | Signo y suavizado | 1,92 s / 905 MiB |
| 122359 | 49/49 | 109/109 | 500/500 | Signo y suavizado | 2,04 s / 903 MiB |
| 124901 | 49/49 | 101/101 | 500/500 | Signo y suavizado | 2,94 s / 844 MiB |

Los 500 casos son iguales para cada entrega, con semilla 41027. Las 2000 comparaciones incluyen interpolación escalar, suavizado por tesela con la misma primitiva SciPy exigida por contrato, máximos, regiones por recorrido de vecinos, procedencia, orden inverso, tipos y conservación de entradas. El control original de 144 casos con identificadores de signo y las comprobaciones adicionales de rechazo de booleanos, flotantes e identificadores repetidos ya habían pasado al verificar 4D. Los tiempos de geometría y RSS proceden de los registros privados originales.

**Valoración local provisional según la rúbrica de cvtask, 10/10 en las cuatro.** Parte A completa. En B1 no apareció otro fallo de contrato. B2 cumple precisión y límites medidos. B3 conserva API, tipos y entradas en las comprobaciones. B4 documenta la limitación de resolución y comparte la fusión. B5 incluye valores independientes, validación y uniones con plan_tiles. No acredita por sí sola el umbral de revisión independiente. Las implementaciones de control recalculan mapas para la procedencia. Las de reparto conservan mapas preparados. La de 120245 recorre las teselas por región y podría escalar peor con mucha fragmentación. No se demostró una regresión en la geometría probada.

**La cobertura sigue discriminando.** Se ejecutaron las pruebas propias sin cambios y luego con cuatro fallos deliberados, uno por proceso sobre copias. Cada batería detectó dos de cuatro. Todas detectaron omitir suavizado en fuse_tiles. Tres detectaron rechazar índices negativos y solo una la pérdida de precisión de la media. Ninguna detectó intercambiar x e y en el orden de regiones. Esto mide la sensibilidad de las pruebas, sin atribuir esos defectos al código entregado. No comparar este recuento directamente con los 16 fallos de la revisión de 4C.

### Ensayo CPU de validación

**Hipótesis.** Solapar las pruebas generales y las que usan datos permite ahorrar tiempo sin alterar funciones de vision-ad. Se ejecutó compare_gates.sh sobre la copia final 114339, en orden serie, concurrente, concurrente, serie. Dos espacios de nombres separados, acceso de solo lectura y datos visibles únicamente en el grupo correspondiente. Se comprobó igualdad de los 169 identificadores de prueba con multiplicidad, sin fallos, errores ni omisiones.

| Modo | Medidas | Media |
|---|---|---:|
| Serie | 29,078 y 29,034 s | 29,056 s |
| Concurrente | 20,075 y 19,377 s | 19,726 s |

**Medido** en esta copia, 9,330 s menos por comprobación (32,1 %). **Extrapolación** a seis repeticiones idénticas, unos 56 s. Dos observaciones por modo en un solo estado final no demuestran el ahorro con agentes activos. No se midió memoria máxima conjunta. Mantener el lanzador original hasta validar la memoria, la interrupción de ambos procesos, la propagación de errores y el control de alcance anterior al acceso a datos. No sumar esta estimación a la caché experimental de 4D.

### Batchtask v1

[Contrato público](scripts/basalt-lab/batchtask/public/SPEC.md) · [Procedimiento](scripts/basalt-lab/batchtask/README.md) · [Calibración](scripts/basalt-lab/results/2026-12-31/batchtask-4e.json).

Se diseñó una tarea nueva de informes de inferencia por lotes con reintentos, concurrencia, ventanas temporales y aritmética exacta. Tres auxiliares probados por separado y un informe integrado. La referencia y el generador de casos se implementaron por separado durante esta fase. El evaluador compara resultados fuera de los espacios del candidato. Las salidas esperadas, los controles negativos y la solución de referencia están solo en ~/strata-poc/bench-private/batchtask-v1/ con permisos del propietario. El paquete público contiene exclusivamente contrato, esquema, ejemplos, archivos iniciales y directorio de pruebas. No incluir informes ni archivos privados en la entrada del modelo.

| Área | Referencia CPU |
|---|---:|
| C++20, unión y concurrencia | 96/96 |
| SQLite, selección de reintentos | 96/96 |
| TypeScript, orden y redondeo exactos | 98/98 |
| Python, integración y validación | 147/147 |
| Total privado | 437/437 |
| Ejemplos públicos adicionales | 3/3 |

La primera calibración de 413 casos solo detectó el fallo de precisión en uno. Se añadieron 24 comparaciones cercanas antes de congelar v1. La versión final rechazó la plantilla vacía y las siete referencias defectuosas. Las discrepancias fueron 94 en intervalos, 79 en SQL, 25 en precisión, 4 en validación, 2 en conflictos, 89 en contabilización y 83 en recorte. Una repetición reprodujo las huellas, los recuentos y los controles. Node del sistema falló con ERR_NO_TYPESCRIPT. Se usó el Node local v22.23.4 con soporte TypeScript montado de solo lectura. No hubo descargas.

**Límites y decisión.** Estas mediciones son de calibración. No hay dato de Mistral en Batchtask. Los casos se relacionan entre sí y el juez de salidas no acredita por sí solo el uso de los auxiliares, la complejidad ni la calidad de las pruebas propias. Se exige revisión adicional. CUDA y rendimiento de inferencia quedan fuera de esta fase CPU. Conservar la configuración actual del motor.

### Continuación propuesta · 4F

1. Revisión externa ciega de 4D. Entregar únicamente código y pruebas anonimizados, especificación 4D y rúbrica. No mostrar tiempos, etiquetas de variante ni este informe.
2. En CPU, adaptar el lanzador de agentes al paquete público de Batchtask, probarlo con un agente simulado y verificar aislamiento, compilación, errores, límites, interrupción y ausencia de pistas privadas. Fijar antes de medir la revisión de arquitectura y pruebas propias.
3. Reservar la batería privada para entregas cerradas. Para comparar cambios de motor, medir primero una referencia y usar conjuntos nuevos para optimización. Requerir autorización nueva antes de cualquier ventana GPU.

## Fase 4F · Lanzador de Batchtask en CPU · 31 de diciembre de 2026

**Alcance.** Base 1e7f279. Sin GPU, modelo, servicio de inferencia ni cambios de producción. Se usaron procesos locales aislados con Bubblewrap y CPU. La red del simulador se limita a loopback dentro de su espacio y un relé Unix hacia un servidor HTTP ficticio del host en puerto efímero. No se accedió a los puertos de producción ni a un contenedor experimental.

### Protocolo fijado antes de medir

- [Rúbrica](scripts/basalt-lab/batchtask/RUBRIC.md) con veinte comprobaciones de medio punto. Se exige corrección funcional por componente y revisión del uso real de auxiliares, pruebas y arquitectura. La decisión de calidad queda separada de velocidad y tiempo total.
- [launch.py](scripts/basalt-lab/batchtask/launch.py) crea una copia pública. Etapas SQL, C++20, TypeScript y Python. Cada etapa conserva los archivos de las anteriores. Solo integración puede corregir los cuatro. Los cambios se limitan además a tests/. Se comprueban alcance, tipos de archivo, tamaños, enlaces, huellas y presencia literal de la credencial efímera. Se bloquean ejecuciones simultáneas sobre la misma carpeta.
- Las validaciones públicas se derivan del ejemplo y se repiten en las etapas posteriores. Compilación y ejecución en entornos independientes del agente, sin credencial, servidor ni montajes privados. Se exige tests/README.md y un tests/run.py ejecutable mediante Python. Un código de salida cero no acredita cobertura.
- Cada intento parte del último árbol aceptado. Se descartan ediciones rechazadas. La actualización del estado es atómica. Se verifica la huella de los archivos del protocolo y del punto de control al reanudar. Por defecto, dos intentos por etapa y 900 s por agente. No hay un plazo global del supervisor en esta versión. Los registros de intento contienen únicamente etapa, resultado y tiempos.
- [finish.py](scripts/basalt-lab/batchtask/finish.py) rechaza simulaciones, entregas abiertas, árboles alterados y evaluaciones repetidas. Genera una copia para la evaluación externa de una entrega real cerrada. La entrada directa de grade.py redirige al cierre para puntos de control gestionados. La separación se basa en permisos y estado local, sin pretender impedir que el propietario del equipo modifique sus archivos.

### Verificación

[Procedimiento CPU](scripts/basalt-lab/batchtask/README.md) y [mediciones](scripts/basalt-lab/results/2026-12-31/batchtask-4f.json). La primera invocación falló por una importación de sys ausente, corregida antes de las pruebas. La batería final pasó 8/8 en 23,137 s. Cubrió exportación pública, entorno sin GPU ni variables heredadas de prueba, límites de alcance y propiedad, enlaces simbólicos y duros, FIFO, credencial ficticia en una salida, error de agente, expiración del plazo, compilación defectuosa, respuesta inválida, fallo de pruebas propias, cambios de modo, bloqueo, interrupción SIGTERM, recuperación sin repetir SQL y detección de alteración del punto de control. El cierre positivo se verificó con juez ficticio y el rechazo de la simulación antes de cargar los casos privados.

| Simulador, una ejecución limpia | Tiempo del intento con controles |
|---|---:|
| SQL | 0,359 s |
| C++20 | 0,843 s |
| TypeScript | 0,911 s |
| Integración Python | 1,029 s |

**Interpretación.** Las cuatro etapas se aceptaron al primer intento. El simulador devuelve respuestas preparadas para el ejemplo, por diseño. Es una prueba del protocolo. Estos tiempos no permiten estimar el rendimiento del modelo. Se repitió por separado la calibración de la referencia privada cerrada de 4E. Coincidieron huellas y recuentos públicos y privados (3/3 y 437/437), siete controles negativos y rechazo de la plantilla vacía. Ningún agente simulado recibió los casos privados.

### Revisión pendiente de 4D

[blind4d.py](scripts/basalt-lab/cvtask/blind4d.py) preparó localmente cuatro copias en orden aleatorio con el contrato común, los criterios de revisión B1–B5 y el módulo de apoyo. La primera verificación detectó el nombre de una guía en un comentario de tiling.py. Se neutralizó en las copias y se regeneró el paquete. Implementaciones y pruebas son idénticas a los puntos de control finales. El directorio ~/basalt-cvtask-runs/blind-4d-cpu-4f/review/ contiene 14 archivos y se mantiene aparte de la correspondencia privada. No se enviaron ficheros ni se obtuvo un dictamen independiente. Codex conoce la correspondencia histórica y no puede aportar esa independencia con otra lectura en esta sesión.

### Siguiente paso propuesto · 4G

1. Obtener la revisión independiente de 4D desde una sesión sin contexto previo usando solo review/. Registrar las deducciones antes de revelar los resultados. No cambiar las notas provisionales de 4E mientras siga pendiente.
2. En CPU, adaptar supervisión y telemetría para Batchtask. Ensayar cancelación global y restauración simulada, medir uso de recursos, validar identidad del servidor antes de conectar y añadir contadores de cliente sin contenido. El modo de laboratorio real no se ha ejecutado. El lanzador por sí solo no arranca ni restaura servicios.
3. Congelar el protocolo antes de la referencia real. Solo con autorización nueva para GPU, evaluar el modelo en una copia limpia y reservar los privados para después del cierre. No cambiar el motor ni la configuración de producción.

## Fase 4G · Revisión independiente y supervisión en CPU · 31 de diciembre de 2026

**Alcance.** Base 58fccd3. Sin consultas ni uso de GPU, inferencia, Docker, systemd, servicio real, cambios del motor ni cambios de producción. Solo se ejecutaron programas locales de CPU y servidores HTTP ficticios en loopback. Las copias del benchmark y las pruebas originales de 4D se mantienen intactas.

### Corrección de la evaluación de 4D

Con autorización expresa, un revisor nuevo sin historial leyó únicamente el paquete anónimo preparado en 4F. Se guardó el [acta de deducciones](scripts/basalt-lab/results/2026-12-31/revision-ciega-4g.md) antes de consultar la correspondencia. El coordinador comprobó las huellas de las copias, contrastó las hipótesis mediante [sondas de CPU](scripts/basalt-lab/cvtask/verify4g.py) aisladas y aplicó la rúbrica a los datos externos. Las copias y el fichero privado de correspondencia siguen fuera de Git.

**El 10/10 de 4E era provisional y omitía defectos reales.** La generación anterior de escenas no cubría desbordamiento de la suma intermedia, tipos de excepción para enteros extremos ni el espacio de nombres del módulo. Se mantienen los resultados medidos de 4D, incluidos 49/49 ocultos, pruebas propias sin fallos y 21 000 casos diferenciales por entrega. Todos los tiempos y picos de memoria de geometría registrados en 4E satisfacen B2. Se parte de 10 y se restan los puntos indicados. El revisor no conocía resultados ni asignó notas finales.

| Entrega | B1 media | B3 exportación | B3 excepción | B4 duplicación | Nota coordinada |
|---|---:|---:|---:|---:|---:|
| 114339 | −1 | −1 | −1 | 0 | 7/10 |
| 120245 | −1 | −1 | −1 | −0,5 | 6,5/10 |
| 122359 | −1 | −1 | 0 | 0 | 8/10 |
| 124901 | −1 | 0 | −1 | 0 | 8/10 |

- B1. Las cuatro devolvieron media infinita para una región constante de cuatro píxeles de valor 1e308. La media aritmética es finita y representable. El contrato exige ese resultado con aritmética float64. No se descuenta otra vez en B2.
- B3. Se aplica literalmente la sección de API pública de SPEC.md, líneas 53–56, que exige los nombres indicados. Solo 124901 expone TileOrigin en vsx.segment. Si se considerase que esa importación solo documenta las anotaciones, recuperarían un punto las otras tres. La interpretación estricta se aplica por igual.
- B3. Con sigma o gsd_mm igual a −10 elevado a 400, las dos entradas son negativas. Solo 122359 devolvió ValueError en ambos casos. Las otras propagaron OverflowError al convertir antes de validar. Se descuenta una sola vez por entrega.
- B4. En 120245 se repite la lista de mapas y la llamada de fusión en _fuse y segment_view. Se acepta la deducción por duplicar esa secuencia. B5 sin deducciones según los criterios enumerados. El acta identifica pruebas ausentes y la sensibilidad a fallos sigue siendo limitada.

La nueva valoración no acredita 9,5/10. Las entradas extremas no representan la frecuencia de fallos en producción. Las notas históricas se obtuvieron con otras sondas. No inferir una regresión de Basalt por este cambio de cobertura ni incorporar casos privados a instrucciones del modelo.

### Batchtask · supervisión y telemetría

[Procedimiento](scripts/basalt-lab/batchtask/README.md), [resultados](scripts/basalt-lab/results/2026-12-31/batchtask-4g.json) y [huellas congeladas](scripts/basalt-lab/batchtask/protocol-4g.json).

- supervise.py inicia, detiene, vuelve a levantar y verifica un servicio HTTP temporal en el mismo puerto efímero con la misma clave. Lo elimina tras verificar. Solo lanza el simulador. Se probaron un plazo global, SIGTERM, fallo de restauración y reanudación. El lanzador también tiene alarma global de 2700 s por defecto, además del límite individual. Cada reanudación recibe otro presupuesto.
- telemetry.py contrasta /health y /v1/models antes de cada intento, sin seguir redirecciones ni utilizar proxies. Comprueba modelo, contexto, motor, disponibilidad, rechazo sin credencial y lista autenticada. Se contrastó el contrato con serve/handler_pages.py:33–44, handler.py:550–563, router.py:239–253 y service_core.py:209–225 del árbol local 0.12.0. No se contactó con un servidor real. Estos controles no demuestran la identidad del contenedor.
- Se procesan eventos stream-json en memoria y se conservan solo contadores, estados y tiempos. Las líneas mayores de 1 MiB se omiten y se contabilizan. Falta de resultado único correcto impide aceptar un intento. Los tokens del simulador son sintéticos. El primer evento del asistente no mide TTFT del motor.
- freeze.py comprueba el protocolo, las huellas del informe de calibración y las herramientas. Antes de una generación real se comprueban los archivos públicos sin abrir los casos privados. La verificación completa y el cierre real también cotejan las huellas privadas. Un cambio exige investigar y separar series. La congelación no impide modificar los archivos del host.

| Ensayo simulado | Duración con limpieza del hijo | Hasta verificar servicio ficticio | CPU hijos | RSS máximo muestreado | Resultado |
|---|---:|---:|---:|---:|---|
| Limpio | 3,524 s | 3,527 s | 0,390 s | 120 968 KiB | 4/4 |
| Bloqueo en C++, límite 3 s | 3,144 s | 3,149 s | 0,216 s | 79 716 KiB | SQL conservado |
| Reanudación | 3,217 s | 3,220 s | 0,347 s | 119 736 KiB | C++, TypeScript y Python aceptados |

Los tres ensayos verificaron restauración simulada. La medición empieza al terminar la parada ficticia. La suma de RSS por árbol puede contar páginas compartidas varias veces o perder picos breves. CPU de hijos corresponde a RUSAGE_CHILDREN. No extrapolar a memoria o rendimiento del motor. El límite activa cancelación y no incluye el tiempo necesario para terminar procesos y restaurar.

**Validación.** 17/17 pruebas conjuntas en 34,100 s. Se verificaron además eventos malformados, campos no numéricos, rechazo de redirección, contexto incorrecto, modelo distinto, servidor abierto, clave inválida, resultado de error con proceso exitoso, fallo de restauración y deriva de protocolo. No se usó el cliente real. No se obtuvo una entrega del modelo ni se calificó al simulador con la batería privada.

### Continuación propuesta · 4H

1. Mantener el núcleo de 4G congelado. Preparar y probar con dobles un supervisor de infraestructura que incluya verificación de imagen, contenedor, puerto, montajes, memoria, reserva y restauración en una salida de error. Asegurar la compatibilidad con el cliente real mediante un servidor de respuestas sintéticas y sin GPU.
2. Antes de cualquier ensayo de inferencia, solicitar autorización explícita nueva con duración, límites y procedimiento de restauración. No usar supervise.py como gestor de producción. Evaluar la entrega cerrada solo después de restaurar.
3. Medir calidad con la rúbrica de Batchtask y una revisión independiente. Considerar entradas numéricas extremas y API pública en la estrategia general de evaluación sin filtrar material reservado.

## 4H · Cliente real con respuestas sintéticas y supervisor con dobles · 31 de diciembre de 2026

**Alcance.** Solo CPU. Se comprobó el bloqueo 4G con freeze.py antes y después del desarrollo. Sin consultas a GPU, servicios, Docker o API de producción. Sin cambios en pesos, motor, configuración, juez, rúbrica ni lanzador congelado. [Procedimiento](scripts/basalt-lab/batchtask/README.md) y [agregados y huellas de 4H](scripts/basalt-lab/results/2026-12-31/batchtask-4h.json).

**Medido.** 31/31 pruebas en 34,729 s, incluidas 14 de infraestructura. Aparte, client_rehearsal.py invocó launch.agent con Claude Code 2.1.358 en Bubblewrap, clave efímera y servidor local sintético. Se conservó únicamente telemetría agregada.

| Messages | Límite | Peticiones | Reintentos del cliente | Resultado observado |
|---|---:|---:|---:|---|
| SSE correcto | 45 s | 2 | 0 | Dos turnos, una escritura verificada y confirmada, un resultado correcto |
| 401 exploratorio | 45 s | 7 | 7 | Cancelación por plazo, cero resultados |
| 401 repetido | 8 s | 4 | 4 | Cancelación por plazo, cero resultados |

En la ejecución positiva registrada hubo cinco eventos, sin errores de herramienta ni líneas malformadas. Los 0,309 s al primer evento del asistente corresponden al cliente y al servidor sintético. No miden TTFT de Mistral. El primer control negativo esperaba un rechazo inmediato y falló esa expectativa. Se acortó el límite del ensayo y se verificó la cancelación, sin cambiar el límite de 4G. La comprobación de salud y modelos puede pasar mientras falla la autorización de Messages. No se puede asumir que el cliente terminará rápidamente.

**Política simulada.** infrastructure.window toma como referencia scripts/mistral-create.sh y cvtask/window_cvtask.sh. Contrasta contenedor, imagen, huella de configuración, modelo, contexto 262144, reserva 2048 MiB, puertos y montajes. Exige ausencia de clientes y laboratorio libre antes de parar. Tras la parada ficticia exige más de 50000 MiB de RAM disponible. Inspecciona la copia antes del arranque y su identidad y salud durante la ejecución. Cancela ante cinco muestras consecutivas con RAM inferior a 1200 MiB o VRAM libre inferior a 700 MiB, lectura inválida, pérdida de identidad, plazo o fallo del hijo. El límite simulado de 2700 s incluye la transición inicial y excluye la recuperación. Se exige cierre válido y se intenta restaurar incluso si falla la limpieza. Se verificaron creación parcial, interrupción durante ejecución y limpieza, conservación de un laboratorio ajeno y rechazo de una restauración con identidad o configuración distintas.

**Límites y decisión.** Los dos ensayos son independientes. No se probó la API real de Basalt, una entrega completa del cliente, la fidelidad de las observaciones del host ni la restauración de un servicio real. Las cifras de memoria son umbrales de ensayo heredados. No hay evidencia adicional sobre calidad, velocidad del modelo ni perfiles de expertos. Mantener el núcleo 4G y la evaluación privada separados.

### Continuación propuesta · 4I en CPU

1. Integrar el cliente sintético como hijo del supervisor con dobles. Probar cancelación durante una herramienta, plazo, pérdida de servicio, señales y limpieza del árbol y del relé. Verificar que un fallo impide el cierre y que la reanudación conserva solo etapas aceptadas.
2. Probar un límite externo de reintentos consecutivos con errores persistentes y transitorios. Los contadores actuales se consolidan al terminar el proceso. Para cortar antes se necesita observación en curso. No confundir un reintento con un 401 confirmado. Versionar por separado cualquier cambio del protocolo.
3. Preparar la normalización de inspecciones con muestras ficticias y probar exclusión mutua, propiedad efectiva del puerto y recuperación independiente ante caída del supervisor. Antes de inferencia presentar duración, límites y restauración y solicitar autorización nueva. Calificar solo tras restauración verificada y con revisión independiente.

## 4I · Supervisión del cliente real sobre respuestas sintéticas · 31 de diciembre de 2026

**Alcance y reproducción.** [Instrucciones](scripts/basalt-lab/batchtask/README.md) y [dos series finales con huellas](scripts/basalt-lab/results/2026-12-31/batchtask-4i.json). Solo CPU. Se comprobaron las huellas de 4G y de los tres archivos de 4H. Sin consultar GPU, producción, Docker o servicios externos. La sonda y el observador se inyectan en memoria en un proceso de ensayo separado. El estado permanece marcado como simulado.

**Medido.** 38/38 pruebas en 34,937 s. Además, dos repeticiones de cinco ventanas con Claude Code 2.1.358. Tiempos de pared de la ventana simulada, incluida la comprobación de huellas del hijo y la recuperación. El primer prototipo sin esa segunda comprobación tardó 2,635 s en cortar los reintentos. Se conservan por separado las medidas finales comparables.

| Escenario | Serie 1 | Serie 2 | Estado comprobado en ambas |
|---|---:|---:|---|
| 401 persistente | 3,975 s | 3,925 s | Tres rechazos y tres reintentos, cancelación, solo SQL aceptado |
| Reanudación con un 401 transitorio | 5,233 s | 5,352 s | Escritura y confirmación, cuatro etapas aceptadas, SQL intacto sin repetir |
| SIGTERM al hijo | 2,215 s | 2,225 s | Herramienta en curso interrumpida, solo SQL |
| Pérdida de salud inyectada | 2,216 s | 2,214 s | Herramienta en curso interrumpida, solo SQL |
| Límite de 5 s | 5,155 s | 5,082 s | Herramienta en curso interrumpida, solo SQL |

**Evidencia.** integrated.py ejecuta infrastructure.window con un doble y un hijo real. Watch observa en memoria la salida de telemetry.Client. El supervisor consulta los contadores aproximadamente cada 40 ms mientras espera. Elegimos como hipótesis de trabajo tres eventos api_retry seguidos sin progreso del asistente. Los 401 se conocen por el servidor sintético. El contador del cliente por sí solo no permite conocer la causa. El límite evitó esperar al plazo global en el caso persistente y toleró un fallo aislado. Falta calibrarlo ante errores transitorios más prolongados. No activar en producción.

El cliente ejecutó una escritura de prueba o sleep 30 antes de la implementación de C++. El simulador generó los archivos de las cuatro etapas y se aplicaron los controles públicos. Se comprobó la secuencia de intentos, la huella de SQL y el descarte de la etapa incompleta. Los diez puertos temporales rechazaron conexiones al terminar, se retiraron los 24 directorios de relé y no quedó vivo ningún PID observado. El muestreo de /proc puede omitir procesos breves. No hubo inferencia, calificación privada ni medición de tokens o calidad.

**Recuperación y límites.** observations.normalize contrasta inspecciones ficticias, montajes, enlaces declarados y efectivos y propietarios de puertos aportados por el ensayo. Se rechazaron propietarios ajenos, ambiguos y escuchas adicionales. En test_guardian el padre mantuvo un bloqueo exclusivo, el segundo proceso comprobó la contención y terminó abruptamente con código 73 tras la parada del servidor temporal y el arranque ficticio del laboratorio. El padre recuperó el mismo puerto y comprobó la identidad HTTP y autenticación. La prueba de caída fue independiente del cliente. El bloqueo requiere una ruta común estable. No se demostró propiedad de puertos reales de Docker ni recuperación de producción.

### Continuación propuesta · 4J en CPU

1. Unir la recuperación independiente y el ensayo integrado. Provocar caída del supervisor mientras la herramienta y el relé siguen activos. Comprobar limpieza incluso sin finally del supervisor y exclusión entre dos intentos con una misma ruta privada.
2. Inyectar dos y tres fallos transitorios consecutivos y respuestas lentas para medir falsos cortes. Mantener el límite fuera del lanzador congelado. Decidir con esos resultados si conservarlo.
3. Preparar el procedimiento de una primera ventana de referencia con límites de duración y recuperación. Antes de inferencia solicitar autorización explícita nueva. Evaluar solo una entrega real cerrada tras verificar la restauración y conservar la revisión independiente de calidad.

## 4J · Cierre experimental y dictamen · 31 de diciembre de 2026

**Decisión.** Conservar Basalt 0.12.0, perfil original y generación especulativa automática con la configuración de producción. Ninguna variante ensayada demuestra a la vez 135–150 tokens/s, corrección funcional, calidad acreditada de al menos 9,5/10 y una reducción reproducible del tiempo de entrega. Es un resultado sobre las configuraciones probadas. No establece un límite físico del hardware.

### 4J en CPU

[Procedimiento y límites](scripts/basalt-lab/batchtask/README.md) y [resultados agregados](scripts/basalt-lab/results/2026-12-31/batchtask-4j.json). 41/41 pruebas en 34,698 s. Se verificaron el protocolo congelado y las huellas de 4I. En resilience.py el controlador terminó abruptamente con código 73 mientras el cliente ejecutaba una herramienta. El padre conservó el bloqueo, limpió hijo y relés y recuperó el servidor temporal en el mismo puerto. Solo quedó SQL aceptado y ningún proceso observado seguía vivo. Se trata de una prueba de recuperación con infraestructura simulada.

| Fallo sintético en Messages | Duración | Resultado |
|---|---:|---|
| Dos 401 transitorios | 7,182 s | Recuperación y cierre |
| Tres 401 transitorios con corte | 4,055 s | Cancelación, entrega incompleta |
| Tres 401 transitorios sin corte por racha | 8,991 s | Recuperación y cierre |
| Primera respuesta demorada 4 s | 9,163 s | Cierre sin reintentos |

**Hipótesis descartada.** Tres reintentos por sí solos no distinguen un fallo persistente de uno transitorio. Se mantuvo la ruta congelada con sus límites temporales. Los resultados sintéticos no puntúan la entrega.

### Única ventana real de referencia

Autorización expresa para una ventana de 45 minutos más restauración. Se utilizó una unidad transitoria de usuario con recuperación adicional en ExecStopPost. La sesión directa no podía ejecutar sudo. Se comprobaron los permisos de la unidad y se ensayó su lanzamiento sin parada. El controlador [reference_window.py](scripts/basalt-lab/batchtask/reference_window.py) verificó servicio, imagen, contenedor, conexiones, montajes, contexto, autenticación y huellas. Se detuvo mistral.service y se creó un laboratorio temporal con la misma imagen por ID, copia de configuración, pesos de solo lectura y clave efímera. Un único cliente Claude Code 2.1.358 en Bubblewrap, Basalt 0.12.0, Mistral 5 Nano MXFP4, contexto 262144 y reserva 2048 MiB.

| Etapa | Intento y controles | Herramientas | Privados superados |
|---|---:|---:|---:|
| SQL | 211,248 s | 32 | 96/96 |
| C++ | 204,989 s | 44 | 96/96 |
| TypeScript | 248,030 s | 41 | 98/98 |
| Python e integración | 446,638 s | 42 | 147/147 |
| Total | 1110,905 s | 159 | 437/437 |

- Las cuatro etapas se aceptaron al primer intento. Cero errores de herramienta, reintentos API, compactaciones o eventos malformados registrados. Los controles públicos sumaron 4,425 s dentro de los intentos.
- 112 solicitudes, 102 455 tokens de salida, 979,035 s estimados de generación y **104,65 tokens/s ponderados**. La tasa divide los tokens por la suma de tiempos reconstruidos desde las tasas por solicitud del motor. El prefill acumuló 107,3 s. TTFT mediano 0,4 s y máximo 15,0 s. Entrada máxima de 72 300 tokens. No equiparar estas peticiones con prefijos reutilizables a un barrido en frío.
- Arranque hasta laboratorio listo 47,42 s. Hasta el fin del trabajo supervisado 1160,45 s. En 1159 muestras, mínimos de 2101 MiB de VRAM libre y 7199 MiB de RAM disponible. Ninguna muestra bajo los umbrales de parada. La ventana no demuestra estabilidad durante horas.
- Indisponibilidad hasta restauración verificada 1207,86 s, incluidos unos 47,4 s de recuperación. Se retiró el laboratorio identificado por etiqueta e ID, se eliminó la clave temporal y se verificaron servicio activo y habilitado, mismo contenedor, imagen y configuración, puerto de laboratorio libre, rechazo sin credencial, contexto, modelo y respuesta aritmética. Sin cambios persistentes de producción. Autorización consumida.
- Solo después de restaurar, finish.py validó el punto de control y las huellas y ejecutó la evaluación privada en CPU en 2,971 s de pared. No sumar esta cifra a los intentos como si incluyera arranque, restauración y revisión. Archivos locales bajo ~/basalt-batchtask-runs/20261231-153508-57ab0270.window. [scorecard.py](scripts/basalt-lab/batchtask/scorecard.py) reconstruye los agregados sin repetir la evaluación.

### Calidad y sondas adicionales

Inspección local con conocimiento de los resultados. winners.sql aplica el máximo antes del filtro inferior. sweep.cpp agrupa extremos iguales y ordena en O(N log N). summary.ts utiliza productos cruzados y redondeo entero con BigInt. report.py separa validación, selección SQLite y agregación. Cierra cada conexión y llama a cada ejecutable una vez por lote. tests/run.py incluye 19 métodos, referencias alternativas y escenarios aleatorios deterministas. tests/README.md explica ejecución, precisión y coste. Los tres auxiliares se usan realmente.

En copias desechables aisladas, diez casos de 20 000 eventos con identificadores de trabajo distintos por caso, intento 999999, un millón de tokens por evento e intervalo [0,1) dieron los totales esperados en 2,53 s de pared. Un caso de 20 001 eventos se invalidó sin alterar el caso válido adyacente. No forman parte de los 437 casos.

El control sin cambios pasó. Las pruebas propias fallaron ante 9 de 12 alteraciones individuales. Detectaron invertir el máximo de intento, excluir el final igual a hi, dos errores de unión o pico, dos errores de redondeo u orden, aceptar booleanos como enteros, omitir conflictos y suprimir el recorte inferior. No detectaron excluir exactamente 20 000 eventos, el intento 999999 o 1 000 000 de tokens. La implementación sin alterar sí los admite. No se modificaron el juez ni la entrega. Este análisis exploratorio no otorga por sí solo una nota de 9,5/10. Paquete anónimo local preparado para revisión independiente, sin trazas ni métricas.

### Balance frente a los objetivos

| Objetivo | Evidencia y decisión |
|---|---|
| 135–150 tokens/s | No alcanzado. Batchtask 104,65. Las cuatro ejecuciones de cvtask 4D suman 318 469 tokens en 2730,6 s de generación, 116,63 t/s. Las cargas son distintas. |
| Corrección y calidad | 49/49 ocultos en las cuatro de 4D y 437/437 en Batchtask. La revisión estricta de cvtask dejó 6,5–8/10. No se acredita 9,5/10 sostenido. |
| Tiempo hasta solución correcta | 18 min 31 s de intentos en Batchtask. Una referencia no demuestra mejora. En 4D el control tardó 1000,6 s de media y el reparto 1143,8 s. En v3 aumentó el tiempo total de cinco tareas pese a mejorar la tasa Python. |
| Contexto largo | Contexto configurado intacto. A 152 110 tokens en frío se registraron 43,957 s en original y 44,930 y 45,406 s en A1 y B1. No hay mejora demostrada con la especialización. |
| Recursos y estabilidad | Se respetaron los límites en esta ventana. Los mínimos de 4D muestran que la reserva configurada no garantiza memoria libre instantánea. Falta evidencia de sesiones prolongadas. |

**Estimaciones, sin extrapolar a una mejora real.** En Batchtask, la generación representa aproximadamente el 88,1 % del tiempo de intentos. Llegar a 135 o 150 t/s exigiría aumentar la tasa un 29,0 % o un 43,3 %. Fijando longitud y demás costes, los intentos durarían unos 891 o 815 s. En cvtask 4D la mejora de tasa necesaria sería del 15,8 % o del 28,6 %. Eliminar todos los controles públicos de Batchtask ahorraría menos de cinco segundos y perdería protección funcional.

**Prioridad si se retoma.** Primero, comparar tiempos hasta solución correcta con entradas y rúbrica idénticas y medir generación redundante sin restringir el razonamiento útil. Segundo, perfilar coste marginal de borradores y solapamiento CPU/GPU antes de otra modificación de kernels. Tercero, probar reutilización de prefijos y pasadas de prefill para contexto largo. No repetir perfiles iniciales por tecnología sin evidencia nueva. Ninguna mejora se adopta por velocidad aislada.

### Revisión ciega independiente de Batchtask · Claude Code, 31 de diciembre de 2026

Subagente nuevo de Opus 5.6 sobre una copia del paquete anónimo review-ed73rm4_, sin autor, métricas ni resultados. **9,0/10**, con 9,5 en la lectura indulgente y 8,5 en la estricta. Sin defectos funcionales dentro del contrato. Coincidencia completa con un oráculo propio en 97 casos límite y 5000 aleatorios del informe integrado, unos 3000 de SQL, 4000 grupos de sweep y 4000 listas de summary. Lote máximo de 200 000 eventos en 4,4 s como mucho.

- Las dos deducciones, de 0,5 cada una, corresponden a las pruebas propias. Faltan límites numéricos (attempt, tokens, end, longitud de nombres, aceptación exacta de 20 000 eventos) y conflictos con ambos registros fuera de la ventana, aunque tests/README.md afirma cubrirlos. La segunda depende de la interpretación.
- Detectaron 16 de 26 fallos introducidos. Codex obtuvo 9 de 12 con otra selección. Ambas revisiones coinciden en el hueco de los límites.
- No se alcanza de forma acreditada el objetivo de 9,5/10. La nota no es comparable con las de cvtask.

**Segunda revisión ciega de Batchtask.** Codex asignó 9,5/10 en lectura estática, con una deducción por redundancia. El contraste posterior en CPU confirmó que las pruebas propias dejan pasar un conflicto ignorado cuando ambos registros terminan antes de la ventana. El original sí lo resuelve. Se conservan ambas notas y sigue sin acreditarse 9,5/10 sostenido. Ver [acta, rúbrica y sondas](scripts/basalt-lab/results/2026-12-31/revision-batchtask-4j.md).

**Aplicación.** El método pasa al trabajo diario con [mistral-relay.py](scripts/mistral-relay.py) y su [guía](MISTRAL-RELAY.md). Plan de Opus, una sesión de Mistral por paso, puerta con las pruebas del proyecto y revisión final de Opus. Las instrucciones piden probar el último valor aceptado y el primero rechazado de cada límite. Es una recomendación general, sin casos privados. Su efecto no está medido.

## Cierre del plan de trabajo · 31 de diciembre de 2026

**El plan queda cerrado a petición del usuario.** Las listas de experimentos y ventanas propuestas de las secciones anteriores son historial y no trabajo pendiente. Se conserva Basalt 0.12.0 original con los ajustes de producción. No hay autorización GPU vigente.

| Línea de trabajo | Estado | Motivo | Condición para reabrir |
|---|---|---|---|
| Referencia de cvtask con 0.12.0 | Hecha | Ocho entregas completas, 49/49 en todas, 14,6 a 25,2 min | Versión nueva del motor o del modelo |
| Segunda tarea independiente, Batchtask | Hecha | 437/437 en una ejecución, revisión ciega 9,0/10 | Igual |
| Relé, aislamiento, supervisión y restauración | Hecha | Cero cancelaciones desde 4C, producción restaurada en todas las ventanas | Fallo nuevo |
| Contrato de identificadores | Hecho | Cuatro entregas de 4D correctas | No aplica |
| Perfil de expertos para programación, A1 y B1 | Descartada | Sin mejora demostrada | Evidencia nueva sobre la mezcla real de tareas |
| Regla MTP v3 | Descartada | Tiempo total un 5,1 % mayor en diez peticiones | Medir antes el coste marginal por borrador |
| Reparto explícito por fases | Descartada | Sin ventaja en dos ejecuciones por variante | No aplica |
| Corte tras tres reintentos | Descartada | Cancela fallos transitorios recuperables | Señal que distinga los fallos persistentes |
| 17 trabajadores y spec 3 frente a automático | Aplazada | El control automático eligió 17 trabajadores en siete de las ocho ejecuciones de 4B a 4D. Solo quedaría por aislar spec 3 | Que el automático elija 26 de forma habitual |
| Pasadas de prefill y reutilización de prefijos | Aplazada | Reutilización del 92 al 96 % en cvtask. El prefill supuso unos 107 s de 1111 s en Batchtask | Trabajo habitual con contextos largos en frío |
| Kernels AVX2 y CUDA | Aplazada | Sin mejora general acreditada, dificultad alta | Perfilado que señale un coste dominante |
| Validación concurrente y caché de imágenes del laboratorio | Aplazada | Ahorro estimado de 40 a 56 s por relevo, solo afecta al laboratorio | Nuevas series de cvtask |
| Estabilidad en sesiones de horas | Sin medir | Ninguna ventana superó los 47 min | Se observará con el uso diario |

**Objetivos.** Corrección funcional, alcanzada en las dos tareas. Velocidad de 135 a 150 tokens/s, no alcanzada, con 116,6 en cvtask 4D y 104,7 en Batchtask. Calidad de 9,5/10 sostenida, no acreditada. El punto débil repetido son las pruebas propias del modelo en los límites numéricos, por lo que se mantiene la revisión final de Opus.

**Reproducibilidad.** Los registros originales de v2 y v3 estaban en /tmp y ya no existen. Quedan los agregados en Git, que no se pueden regenerar desde el origen. Los originales de cvtask y Batchtask siguen en ~/basalt-cvtask-runs/ y ~/basalt-batchtask-runs/.

**Restos por limpiar, con autorización expresa.** Cuatro imágenes experimentales sin contenedor, `basalt:0.12.0-coder`, `-coder-trace`, `-coder-v2` y `-coder-v3`, con unos 9 GB propios. La etiqueta `basalt:0.12.0-test` apunta a la imagen de producción y solo sobra el nombre. No se ha borrado nada.

**Continuidad.** El trabajo sigue en [mistral-relay.py](scripts/mistral-relay.py) con tareas reales. No es una fase de este plan.

## Corrección del cierre y plan original · 31 de diciembre de 2026

**El cierre anterior fue prematuro.** Claude Code lo redactó solo con lo registrado en el repositorio. El usuario aportó después el plan original de Codex, que no figuraba aquí. Las fases 4C, 4D y 4E registradas en este documento usan los mismos nombres para trabajos distintos.

| Fase del plan original | Prioridad | Estado | Evidencia o trabajo que falta |
|---|---|---|---|
| 4A. Aislamiento y evaluador | Muy alta | Hecha | Fase 4A |
| 4B. Repetir cvtask para medir consistencia | Muy alta | Hecha | 4B, 4C y 4D registradas. Siete entregas completas más tras la primera |
| 4C. Optimizar las validaciones automáticas | Alta | Hecha | Ejecución concurrente aplicada el 31 de diciembre. Ver la preparación en CPU |
| 4D. Proyectos largos con long24 | Alta | **Hecha** | 64/65 en 1 h 52 min, frente a 64/65 en 3 h 13 min con 0.10.0. Ver el resultado al final |
| 4E. Automático frente a 17/3 | Alta | **Hecha** | Se mantiene el automático. Ver el resultado de 4E al final |
| 5. C++, AVX2 y CUDA | Media | Descartada | Dos cambios AVX2 medidos en CPU, sin ventaja. CUDA sin explorar |
| 6. Políticas de expertos y MTP | Baja | Descartada | Perfiles A1 y B1 y regla v3, sin mejora demostrada |

En el acta de cierre, dejan de ser válidos el cierre del plan y el aplazamiento de 17/3. Siguen vigentes las mediciones, los descartes y los restos por limpiar.

### Preparación en CPU de 4C, 4D y 4E del plan original · 31 de diciembre de 2026

Sin ventanas GPU ni cambios en producción. Ninguna medición de 4D ni de 4E todavía.

- **4C aplicada.** Los dos grupos de pruebas de cada validación se ejecutan a la vez. Medido una vez por modo sobre una entrega de 4D, 29,3 s en serie (11,2 y 18,1) y 18,8 s a la vez, un 36 % menos. Pico de memoria del conjunto 1015 MiB frente a 795 MiB del grupo mayor. En 4D quedaron al menos 6,4 GB disponibles. Probados el fallo de un solo grupo, la interrupción a mitad y la ausencia de procesos restantes. La caché de imágenes no se aplica porque exige modificar pruebas de vision-ad.
- **4D preparada.** [run_cvtask.sh](scripts/basalt-lab/cvtask/run_cvtask.sh) admite `TASK=long24` con el aislamiento y la restauración de cvtask. La referencia privada supera 65/65 en el evaluador. Se omite la caída provocada en el paso 8 de la serie de 0.10.0. Duración estimada de 90 a 120 min, límite 180.
- **4E preparada.** [spec4e](scripts/basalt-lab/spec4e/README.md) alterna ocho arranques con peticiones idénticas y respuestas cortadas a 800 tokens. Regla de decisión fijada antes de medir. Duración estimada 35 min, límite 45.
- **Qué compara 4E.** El motor crea 26 trabajadores, mide 17 frente a 26 y conserva el recuento más rápido. Por defecto propone hasta 3 borradores. `spec: 3` los reduce a 2. La diferencia principal es, por tanto, 3 borradores frente a 2.
- **Comprobaciones.** 6 pruebas de `test_long24`, 5 de `test_spec4e`, 6 de `test_cvtask` y 12 de transporte y validación, todas aprobadas. Incluyen ambas ventanas completas con Docker y systemd simulados, y la restauración tras error, interrupción y falta de memoria. El protocolo congelado 4G de Batchtask no cambió.

### Resultado de 4E · automático frente a 17/3 · 31 de diciembre de 2026

**Se mantienen los ajustes automáticos.** 17/3 no cumplió la regla fijada antes de medir. [Resultados](scripts/basalt-lab/results/2026-12-31/spec-4e.json). Ocho arranques, 152 respuestas medidas, ventana de 31 min con producción restaurada y verificada. Autorización consumida.

| | Automático | 17/3 |
|---|---:|---:|
| Tokens/s ponderados | 109,09 | 110,98 |
| Primer token, petición corta, s | 0,275 | 0,275 |
| Primer token, documento de unos 20 000 tokens, s | 8,48 | 8,43 |
| Aceptación de borradores | 64,8 % | 64,8 % |
| Función validada con 501 casos | 4 de 4 | 4 de 4 |

- **Diferencia.** −1,34 % de tiempo por token para 17/3, intervalo del 95 % de −4,09 a +0,68 %. Por bloques, −5,11, +0,34, −0,02 y −0,49 %. Casi todo procede del primer arranque automático, más lento que los otros tres.
- **Explicación.** El automático eligió 17 trabajadores en los cuatro arranques. El número máximo de borradores apenas actúa, porque el motor ya propone menos. Fueron 0,77 borradores por token en automático y 0,76 con 17/3, y unos 1,99 frente a 1,96 tokens por ventana.
- **Límites.** Cuatro bloques en un solo día. Un efecto inferior al 3 % no se puede descartar, pero no justifica el cambio. No repetir esta comparación con la misma versión del motor.

### Resultado de long24 (4D del plan original) · 31 de diciembre de 2026

**El relevo largo termina con la misma corrección funcional que en 0.10.0 y en bastante menos tiempo.** Una sola ejecución. [Resultados](scripts/basalt-lab/results/2026-12-31/long24-4d.json). Producción restaurada y verificada en 46,3 s. Autorización consumida.

| | 0.10.0, 21 de diciembre | 0.12.0, 31 de diciembre |
|---|---:|---:|
| Pruebas ocultas | 64/65 | 64/65 |
| Duración del relevo | 3 h 13 min | 1 h 52 min |
| Ejecuciones rechazadas | 2 de 34 | 4 de 36 |
| Agente en pasos, revisiones y correcciones, min | 99, 59 y 15 | 64,5, 28,5 y 12,7 |
| Revisión ciega conjunta, misma rúbrica | 7,5 | 7,25 |

- **Comparación.** La duración no mide solo el motor. La serie de 0.10.0 incluyó una caída provocada en el paso 8 y validaciones en serie. El tiempo de agente, 105,7 min frente a 173, es la comparación más limpia, aunque también depende de los tokens generados.
- **Prueba fallida.** `test_s18_table`, la misma que en 0.10.0. Pasa `align` como la cadena `"lr"` y la entrega solo admite lista o tupla. Con listas, los demás casos de esa prueba dan el resultado de la referencia. La especificación no fija el tipo.
- **Pruebas propias.** 1079 de Mistral y 1159 del repositorio completo, todas aprobadas. 1740 líneas de código y 4238 de pruebas.
- **Ejecuciones rechazadas.** Las cuatro (f2, s14 dos veces, s20) tienen el mismo origen. El revisor lee la especificación completa y, en las revisiones 1 y 2, reclamó cambios de los pasos 14 y 20. El primer corrector los rechazó y el segundo los aplicó. Al llegar esos pasos ya no había pruebas que añadir. Costó 7,8 min y ningún error en la entrega. Es un defecto de las instrucciones del laboratorio, sin corregir. Bastaría indicar al revisor que no exija reglas de pasos posteriores.
- **Motor.** 113,9 tokens/s ponderados sobre 590 457 tokens. La generación ocupó el 77 % del relevo y la lectura de contexto el 15 %, con un 95 % de reutilización. Contexto máximo de 116 072 tokens y dos compactaciones, ambas en revisiones.
- **Estabilidad.** Sin reinicios del motor ni uso de swap. Mínimos de 2022 MiB libres en GPU y 6588 MiB de RAM disponible. Es la ventana más larga hasta ahora con 0.12.0, casi dos horas.
- **Sin acreditar.** La variación entre ejecuciones.

### Revisión ciega de long24 · 31 de diciembre de 2026

**Empate en calidad, 7,25 para la entrega de 0.12.0 y 7,5 para la de 0.10.0.** Un solo revisor, Opus 5.6, con ambas entregas etiquetadas al azar y una rúbrica escrita antes de revisar. El 8,5 histórico de la misma entrega de 0.10.0 usó otra rúbrica y no es comparable. Claude Code reprodujo después los cuatro defectos de corrección y la aceptación de registros falsos.

- **Uso normal.** 29 577 comprobaciones por entrega, sin incumplimientos en ninguna.
- **Defectos de 0.12.0, con entradas inválidas o extremas.** `history.append` lanza `TypeError` o `RecursionError` en lugar de `InsightError`. `fmt_fixed` y las tablas fallan con enteros de más de 4300 cifras. `normalise` pierde precisión con vectores de magnitud próxima a 1e-161. `build_prototypes` acepta clases cuya media es cero e inventa un centro.
- **Defectos de 0.10.0.** El mismo de `build_prototypes` en menos casos. `ViewResult` acepta un resultado `OK` con severidad crítica y digest falso, algo que la entrega nueva rechaza. Más reglas duplicadas.
- **Pruebas propias.** Detectaron 14 de 19 alteraciones del código en 0.12.0 y 16 en 0.10.0. En la nueva quedan nombres de prueba que contradicen las enmiendas, consecuencia de las revisiones adelantadas.
- **Material.** Paquete, sondas y correspondencia en `~/basalt-cvtask-runs/blind-long24/`, fuera de Git.

## Cierre definitivo del plan · 31 de diciembre de 2026

**Decisión.** Mantener Basalt 0.12.0 sin modificar, con ajustes automáticos y 2048 MiB de reserva de VRAM. Este cierre sustituye al acta del commit 593674e.

| Fase del plan original | Resultado |
|---|---|
| 4A. Aislamiento y evaluador | Hecha |
| 4B. Consistencia de cvtask | Hecha. Todas las entregas completas pasan 49/49 |
| 4C. Validaciones automáticas | Hecha. 36 % menos de tiempo por validación |
| 4D. Proyectos largos con long24 | Hecha. 64/65 en 1 h 52 min, 7,25/10 |
| 4E. Automático frente a 17/3 | Hecha. Se mantiene el automático |
| 5. C++, AVX2 y CUDA | Descartada por el usuario |
| 6. Políticas de expertos y MTP | Descartada por el usuario |

- **Por qué se descartan 5 y 6.** Un 10 % más de velocidad de generación ahorraría unos 8 min de los 112 de long24, y los ensayos previos no dieron mejora. Reabrir la 5 solo si un perfilado señala un coste concreto, y la 6 con una versión nueva del motor.
- **Objetivos.** Corrección funcional alcanzada en cvtask y Batchtask, y 64/65 en long24 por un formato que la especificación no fija. Velocidad de 135 a 150 tokens/s, no alcanzada, entre 105 y 117. Calidad sostenida de 9,5/10, no alcanzada.
- **Consecuencia práctica.** El motor nuevo acorta el trabajo sin cambio apreciable de calidad. El límite está en entradas inválidas y casos extremos, y las revisiones de Mistral no los encuentran. Se mantiene la revisión final de Opus.
### Seguimiento fuera del plan

- Si se vuelve a usar long24, especificar si align admite cadenas además de listas y tuplas. Limitar cada revisión intermedia a los requisitos de los pasos ya ejecutados. Versionar esos cambios antes de comparar otra serie y mantener el 64/65 original.
- La limpieza de imágenes y contenedores queda pendiente de autorización expresa a partir del 6 de enero de 2027. No hay autorización vigente para nuevas ventanas GPU.
- El siguiente trabajo propuesto es seleccionar una tarea de vision-ad y acordar su alcance antes de usar [mistral-relay.py](scripts/mistral-relay.py). Ver la [guía operativa](MISTRAL-RELAY.md) y el [traspaso](TRASPASO-BASALT.md).

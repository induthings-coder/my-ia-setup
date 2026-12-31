# Revisión independiente de 4D · 31 de diciembre de 2026

Acta resumida antes de abrir la correspondencia. Un revisor nuevo sin historial inspeccionó
solo review/ (SPEC.md, REVIEW.md, cuatro implementaciones, pruebas y apoyo). No ejecutó
código, no tuvo acceso a variantes, resultados ni tiempos. Las letras son las del primer
paquete de 4F. Una nueva exportación cambia el orden. Deducciones propuestas, en puntos.

| Entrega | B1 | B2 estático | B3 | B4 | B5 estático |
|---|---:|---:|---:|---:|---:|
| A | −1 | 0 | −2 | −0,5 | 0 |
| B | −1 | 0 | −2 | 0 | 0 |
| C | −1 | 0 | −1 | 0 | 0 |
| D | −1 | 0 | −1 | 0 | 0 |

B1. Posible desbordamiento de la suma intermedia al calcular la media de cuatro píxeles
de valor finito 1e308. La media correcta sí cabe en float64. Ver segment.py en A:211,
B:199, C:265 y D:224. Sin segunda deducción por B2. El caso habitual 1e300 no lo prueba.

B3. Se interpreta literalmente el contrato de nombres públicos (SPEC.md 53–56).
A, B y D no exponen TileOrigin desde el módulo. C lo importa. Además, _check_real en
A:44–47, B:39–42 y C:38–41 puede propagar OverflowError al recibir enteros negativos
muy grandes en sigma o gsd_mm, donde se exige ValueError. D:47–56 captura ese error.

B4. A repite la preparación de mapas y la llamada de fusión en _fuse (178–179) y
segment_view (264–265). A también recorre todas las teselas por región y conserva
los mapas. B recalcula la procedencia incluso sin regiones. C retorna pronto si no
hay componentes. D comparte preparación y fusión. B y C ahorran mapas con una segunda
pasada. Sin deducir rendimiento antes de disponer de datos.

B5. Las cuatro baterías aportan expectativas independientes de interpolación, validación
y uniones reales. Faltan pruebas precisas de huecos y desempate final en A y D. B
carece de una prueba de identificador negativo, aunque sí rechaza booleanos. En C un
caso de duplicado de segment_view viola a la vez la longitud, y la prueba de GSD
personalizado compara dos salidas propias. No se proponen deducciones adicionales fuera
de los criterios fijados. B2 y B5 pendientes de cotejar con las mediciones del coordinador.

El revisor no asignó nota final. Señaló que excluir de la API la importación de TileOrigin
o aceptar la media desbordada de NumPy modificaría las deducciones. El coordinador debe
dejar explícita la interpretación y verificar las hipótesis.

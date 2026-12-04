# Informe de revisión (Parte 2)

## Veredicto

**No la aprobaría tal cual.** La suite original está en verde (22 tests), pero
solo cubre caminos felices. Al probar los casos que el propio README exige
aparecen **6 problemas**, cuatro de ellos bloqueantes porque producen resultados
incorrectos o errores en la funcionalidad principal de esta parte (modo por
subárbol, registro de ciclos, recuento de ceros y suma de valores vacíos).

He añadido `review/test/AggregatorReviewTest.php` con un test por problema. Son
tests deliberadamente rojos: evidencian los defectos de la entrega actual. Con
la suite original: `OK (22 tests)`. Con los tests de revisión:
`Tests: 30, Assertions: 36, Errors: 1, Failures: 7`.

```bash
cd review
composer install
composer test
```

## Resumen de problemas

| # | Problema | Gravedad | Impacto | Test que lo evidencia |
|---|----------|----------|---------|-----------------------|
| 1 | El `mode` de cada subárbol se resuelve pero nunca se aplica | **Crítica** | Toda la funcionalidad nueva de la Parte 2 da resultados erróneos: un subárbol `max` se suma, un subárbol `count` se suma, etc. | `testSubtreeModeIsAppliedBeforeCombiningWithTheParent`, `testSubtreeCountModeProducesOneValueForTheParent` |
| 2 | Los ciclos en ramas excluidas no se registran | **Alta** | Un ciclo puede pasar en silencio, justo lo que el README prohíbe. Oculta datos corruptos en producción. | `testCycleInsideExcludedBranchIsRecorded`, `testCycleInsideExcludedSubtreeIsRecorded` |
| 3 | `count` usa `empty()` y descarta `0` y `'0'` | **Alta** | Recuentos incorrectos con ceros legítimos (importes, cantidades, etc.). | `testCountTreatsZeroAndZeroStringAsRealValues` |
| 4 | `sum` lanza `TypeError` con `null` o `''` | **Alta** | Un valor vacío tumba toda la consolidación en vez de ignorarse. | `testSumIgnoresNullAndEmptyValuesInsteadOfCrashing` |
| 5 | `max` trunca los decimales con `(int)` | **Media** | Pérdida silenciosa de precisión en el máximo. | `testMaxDoesNotTruncateDecimalValues` |
| 6 | Un `mode` desconocido se ignora en silencio | **Media** | Un typo en configuración cambia la regla de negocio sin error ni traza. | `testUnknownModeIsRejectedInsteadOfSilentlyFallingBack` |

## Detalle de los problemas

### 1. El modo por subárbol no se aplica (crítica)

`collect()` resuelve el `mode` de cada nodo y lo pasa a los hijos
(`review/src/Aggregator.php:94-95`), pero los valores se acumulan todos en un
único array plano y solo se consolidan al final con el modo de la raíz
(`review/src/Aggregator.php:52-62`). El modo del subárbol nunca se usa para
consolidar.

Ejemplo real: raíz `sum` con un subárbol `max` de valores `7` y `3`. Debería dar
`10 + max(7, 3) = 17`; la entrega devuelve `10 + 7 + 3 = 20`. Con `count` pasa lo
mismo: un subárbol que debería aportar `3` aporta la suma de sus valores.

El test que trae la entrega (`testASubtreeCanDeclareItsOwnMode`,
`review/test/AggregatorTest.php:289-304`) no lo detecta porque el subárbol solo
tiene **un** valor, y con un único valor `max` y `sum` coinciden. Es un falso
positivo.

**Decisión propuesta:** consolidar de abajo hacia arriba. Cada subárbol aplica
su modo a sus valores participantes y devuelve un único valor; el padre trata
ese valor como una contribución más y aplica su propio modo.

### 2. Los ciclos en ramas excluidas no se registran (alta)

La detección de ciclo solo incrementa el contador si `$inheritedInclude` es
`true` (`review/src/Aggregator.php:84-90`). El README es explícito: *"Que una
rama participe o no en el resultado no cambia esto: ningún ciclo puede pasar en
silencio."*

Con un nodo `include => false` que se apunta a sí mismo, el resultado es `0`
(correcto) pero `cyclesDetected()` devuelve `0` (incorrecto). Lo mismo ocurre en
un subárbol excluido anidado.

**Decisión propuesta:** registrar el ciclo siempre, con independencia de si la
rama participa o no. El recorrido ya visita las ramas excluidas para detectar
ciclos; solo hay que quitar la condición de `include` al registrar.

### 3. `count` descarta ceros legítimos (alta)

`count()` usa `empty($value)` (`review/src/Aggregator.php:186-189`), que
considera vacíos `0`, `'0'`, `false`, `0.0` y `[]`. El propio docblock dice que
solo `null` y `''` no cuentan. Con `[0, '0', 1, '', null]` la entrega devuelve
`1`; debería devolver `3`.

**Decisión propuesta:** considerar vacío únicamente `null` y `''`. `0`, `'0'` y
`false` son valores que existen y deben contar.

### 4. `sum` revienta con valores vacíos (alta)

`sum()` hace `$total += $value` (`review/src/Aggregator.php:171`). En PHP 8,
`0 + ''` lanza `TypeError: Unsupported operand types: int + string`. La propia
suite de la entrega incluye `null` y `''` en los tests de `count`, así que son
datos esperables; en `sum` tumban la consolidación.

**Decisión propuesta:** para `sum`, ignorar `null` y `''` (equivalente a no
aportar). Si se decide admitir solo números, validar y lanzar una excepción de
dominio con contexto, no un `TypeError` accidental.

### 5. `max` trunca decimales (media)

`max()` devuelve `(int) max($values)` (`review/src/Aggregator.php:204`). Con
`2.5` y `1.9` devuelve `2`, no `2.5`. Además es inconsistente con el resto de
modos y con el tipo de retorno declarado (`int|string`), que no puede
representar decimales.

**Decisión propuesta:** preservar el valor original del máximo y ampliar el
tipo de retorno a `int|float|string` si el negocio admite decimales. Si solo se
admiten enteros, validar la entrada y documentarlo explícitamente; no truncar
en silencio.

### 6. Modo inválido ignorado en silencio (media)

`resolveMode()` devuelve el modo heredado cuando el declarado no está en
`VALID_MODES` (`review/src/Aggregator.php:143-145`). Un `'maximum'` o un `'summ'`
no falla: se consolida con otra regla y el resultado es plausible pero
incorrecto.

**Decisión propuesta:** distinguir "no declara modo" (heredar) de "declara un
modo inválido" (error de configuración). En producción lanzaría
`InvalidArgumentException` para fallar rápido y no corromper datos.

## Decisiones discutibles o ambiguas

Estos puntos no son necesariamente bugs, pero la entrega los resuelve sin
documentarlos y conviene fijar contrato:

1. **Referencias compartidas (DAG).** `testSharedNonCyclicReferenceIsNotACycle`
   decide que un mismo nodo en dos ramas hermanas cuenta dos veces. Es defendible
   para semántica de árbol, pero si esos nodos representan una entidad única hay
   doble conteo. Mantendría el conteo por rama y lo documentaría; si el negocio
   usa el grafo como identidad, deduplicaría por identidad de objeto.
2. **`max` sin valores devuelve `0`.** El test lo fija así, pero `0` puede
   confundirse con un máximo real. Si la ausencia de datos es significativa,
   devolvería `null` o lanzaría una excepción de dominio. Si se mantiene `0`,
   documentarlo como valor centinela.
3. **Mezcla de tipos entre modos.** Si un subárbol `concat` devuelve un string y
   el padre es `sum`, ¿qué se hace? La entrega actual ni siquiera llega a ese
   caso porque ignora el modo del subárbol. Decidiría rechazar combinaciones
   incompatibles con un error explícito, en lugar de castear en silencio.
4. **Deduplicación de `concat` por string.** `1` y `'1'` colapsan al mismo
   valor. Es razonable para el negocio actual (su test de duplicados numéricos
   lo asume), pero conviene documentarlo; si los tipos son semánticamente
   distintos, usaría una clave que incluya el tipo.
5. **`include` no booleano.** `resolveInclude()` compara con `=== true`
   (`review/src/Aggregator.php:125-132`): `1` o `'true'` se tratan como `false`.
   Si la entrada puede venir de JSON/CSV, validaría el tipo o normalizaría
   explícitamente.
6. **Constancia de ciclos.** `cyclesDetected()` solo devuelve un número
   (`review/src/Aggregator.php:66-69`). Para diagnosticar en producción hace
   falta saber qué nodo/rama cerró el ciclo. Expondría el detalle (lista de
   ciclos) además del contador.
7. **Estado estático.** `$cyclesDetected` es estático y se resetea en cada
   `aggregate()`. Funciona en PHP de una petición por proceso, pero impide
   composición/reentrancia y hace frágil el testing en paralelo. Preferiría
   devolver el informe de ciclos como parte del resultado o usar una instancia.

## Tests que faltan en la suite original

- El test de modo por subárbol usa un único valor y no distingue `max` de `sum`
  (`review/test/AggregatorTest.php:289-304`).
- El test de `count` no cubre `0` ni `'0'`
  (`review/test/AggregatorTest.php:175-190`).
- Los tests de ciclos solo cubren ramas incluidas
  (`review/test/AggregatorTest.php:308-344`).
- No hay tests de `sum` con `null`/`''`, de `max` con decimales ni de modos
  inválidos.

## Cumplimiento de restricciones

- No se usan librerías de terceros para la lógica de consolidación. `SplObjectStorage`
  es parte de la biblioteca estándar de PHP.
- El código no muta la entrada y la suite original lo comprueba.

## Conclusión

Bloqueantes para producción: problemas **1, 2, 3 y 4**. Los problemas **5 y 6**
deberían corregirse o aceptarse explícitamente por negocio antes de subir.
Después de corregirlos, añadiría los tests de regresión de este informe a la
suite permanente.

pending-human-review: validar con negocio la semántica de modos mixtos, el valor
de `max` sin datos y la política de referencias compartidas antes de aprobar.

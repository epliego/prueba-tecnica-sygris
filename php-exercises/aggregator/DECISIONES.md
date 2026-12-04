# Decisiones, asunciones y dudas (Parte 1)

## Modelo de datos

- Un nodo es un `stdClass` con `value`, `items`, `include` y `mode`, todos
  opcionales.
- `items` puede contener otros `stdClass` (nodos) o valores sueltos (escalares).
  Un valor suelto solo participa si el nivel que lo contiene participa.
- El árbol se recorre en profundidad y en orden de aparición. El valor propio
  del nodo se procesa antes que sus hijos. Esto fija el orden de `concat`.

## `include`

- La raíz participa por defecto si no declara `include` (se asume `true`).
- Un nodo sin `include` hereda el del nivel del que cuelga.
- Un nodo con `include === false` excluye su propio valor y sus valores sueltos,
  pero **no corta el recorrido**: un descendiente con `include === true` puede
  reactivar su rama. Es el comportamiento del caso
  `testChildCanReactivateAfterExcludedParentBranch`.
- Una rama excluida se sigue recorriendo para poder detectar ciclos. Que no
  aporte valores no significa que se pueda ignorar.

## `mode`

- En esta parte el modo es **global**: se lee de la raíz y se aplica a toda la
  consolidación. La Parte 2 es la que añade modos por subárbol.
- Si la raíz no declara `mode`, se usa `sum`.
- Si la raíz declara un modo desconocido, se usa `sum`. Es una decisión
  conservadora para el núcleo; en la revisión de la Parte 2 propongo fallar
  rápido ante una configuración inválida.

## Semántica de cada modo

- **sum**: suma los valores numéricos que participan. Los valores no numéricos
  se ignoran en este núcleo para no romper con datos sucios.
- **count**: cuenta los valores que existen de verdad. Solo `null` y `''` se
  consideran vacíos. `0`, `'0'` y `false` son valores reales y cuentan.
- **max**: mayor de los valores numéricos participantes. Si no hay ninguno,
  devuelve `0` (misma convención que la entrega revisada).
- **concat**: convierte cada valor a string, elimina repetidos y conserva el
  orden de primera aparición.

## Ciclos

- La detección es por **rama actual**, no por visita global: un nodo repetido en
  dos ramas hermanas (DAG) no es un ciclo; un nodo que apunta a un ancestro sí.
- Al encontrar un ciclo no se sigue recorriendo esa referencia, así que no se
  duplican valores ni se cuelga el proceso.
- Se registra **todo** ciclo, aunque esté dentro de una rama excluida.
- Se expone `cyclesDetected()` (número) y `detectedCycles()` (detalle con el id
  del nodo reencontrado) para no limitar la constancia a un simple contador.

## Asunciones y dudas

- Asumo que los valores de `sum` y `max` son numéricos. Si el negocio necesita
  decimales, habría que ampliar el tipo de retorno y no truncar (ver el informe
  de la Parte 2).
- Asumo que `include` es booleano. Un valor truthy no booleano se trata como
  `false` porque la comparación es estricta.
- Asumo que la reutilización de un mismo nodo en ramas hermanas representa dos
  apariciones en el árbol y, por tanto, se cuenta dos veces. Si esos nodos
  representan una entidad única, habría que deduplicar por identidad.
- No uso librerías de terceros para la lógica de consolidación.

pending-human-review: confirmar los nombres públicos de la API de ciclos y la
política de precisión numérica (`int` vs decimales) antes de integrar.

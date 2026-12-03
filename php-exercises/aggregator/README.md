# Consolidación de estructuras jerárquicas

Trabajamos con datos en árbol: nodos que cuelgan de otros nodos. Cada nodo tiene
un valor propio y, opcionalmente, hijos (que pueden ser otros nodos o valores
sueltos). Necesitamos **consolidar el árbol entero en un único valor**.

El ejercicio tiene **dos partes**: en la primera construyes un núcleo sencillo;
en la segunda revisas, como senior, una entrega más completa que hizo otra
persona antes de subirla a producción.

Restricción técnica para **todo** el código de este ejercicio (el tuyo y el que
revises): **sin librerías de terceros** para la lógica de consolidación.

---

## Parte 1: Construye el núcleo

El código que te pasamos (`src/Aggregator.php`) es un intento previo que **solo
sabe sumar y, encima, da resultados incorrectos**: si lo pruebas con el caso de
abajo no te dará lo que esperas. Además, la estructura real **no siempre viene
limpia**: a veces un nodo acaba apuntando a algo que ya estaba más arriba. El
proceso no puede quedarse colgado por eso.

En cada nivel manda si ese nivel **participa** o no en la consolidación: un nivel
que no diga nada se comporta como el nivel del que cuelga. Y toda la
consolidación se hace de **una** de cuatro formas (sumar, contar, quedarse con el
mayor o concatenar).

### Un caso que sí tenemos claro

```php
$raiz = (object) [
    'include' => true,
    'mode'    => 'sum',
    'items'   => [
        (object) ['value' => 1],
        (object) ['value' => 2],
        (object) ['include' => false, 'items' => [
            (object) ['value' => 3],
            (object) ['value' => 4],
        ]],
        (object) ['items' => [
            (object) ['value' => 5],
            (object) ['include' => true, 'items' => [
                (object) ['value' => 6],
                (object) ['value' => 7],
            ]],
        ]],
        (object) ['value' => 8],
    ],
];
// Esperamos 29 (1 + 2 + 5 + 6 + 7 + 8). El 3 y el 4 quedan fuera porque su nivel
// no participa.
```

### Lo que necesitamos de ti (Parte 1)

- Que funcione y dé resultados correctos (el caso de arriba debe dar **29**).
- Que soporte las cuatro formas de consolidar que usa el negocio: **suma**,
  **recuento**, **máximo** y **concatenación**. Dos matices que el negocio tiene
  claros: el recuento solo tiene en cuenta los valores que existen de verdad (los
  vacíos no cuentan), y la concatenación no repite valores (si uno ya ha
  aparecido, no se vuelve a añadir) y respeta el orden en que fueron apareciendo.
- Que aguante estructuras con referencias reentrantes: además de no quedarse
  colgado, el proceso tiene que **dejar constancia de cada ciclo que detecte**.
  Que una rama participe o no en el resultado no cambia esto: ningún ciclo puede
  pasar en silencio.
- Tus propios tests, en `test/` (`composer test`).
- Un documento breve (p. ej. `DECISIONES.md`) con las **decisiones que has
  tomado, las asunciones que has hecho y las dudas que te han surgido**: qué
  interpretaste cuando esto no lo dejaba claro, y por qué.

Punto de entrada: `Aggregator::aggregate($node)`. Si lo ves, refactoriza lo que
mejore claridad, eficiencia o testabilidad.

---

## Parte 2: Revisa una entrega antes de producción

En `review/` tienes una versión **más completa** del mismo consolidador, hecha
por una persona junior del equipo. Sobre lo anterior, añade que **cada subárbol
pueda consolidarse con su propio modo** (no solo el de la raíz), y trae **sus
propios tests, que pasan en verde** (`cd review && composer test`).

Tu cometido es el de un senior que tiene que **dar el visto bueno antes de subirla
a producción**. Revísala con ese criterio: léela, ejecútala, pruébala como creas
necesario, y decide si la aprobarías tal cual.

### Lo que necesitamos de ti (Parte 2)

Un documento `INFORME-REVISION.md` con:

- Los **problemas** que encuentres, cada uno con su **gravedad** y el impacto que
  tendría.
- En los puntos donde la entrega haya **tomado una decisión discutible o
  ambigua**, qué **decidirías tú** y por qué.
- Por cada problema, **un test que lo demuestre**. Añádelos en `review/test/`
  (junto a los que ya hay). Un problema sin un test que lo evidencie es solo una
  opinión.

No te decimos cuántos problemas hay ni dónde están: eso es justo lo que estamos
evaluando. Que la suite esté en verde no significa que la entrega esté lista.

---

## Cómo ejecutar

```bash
# Parte 1: tu núcleo y tus tests
composer install
composer test

# Parte 2: la suite de la entrega a revisar (y los tests que tú añadas en review/test)
cd review
composer install
composer test
```

### Con Docker (opcional)

Si no quieres instalar PHP ni Composer, usa el entorno Docker del repo: el mismo
PHP 8.4 + PHPUnit 12 para todo el mundo. Desde la **raíz del repo**:

```bash
./run.sh php test      # Parte 1: tu núcleo y tus tests
./run.sh php review    # Parte 2: la suite de la entrega a revisar
./run.sh php shell     # una shell dentro del entorno (PHP 8.4)
./run.sh php run -- vendor/bin/phpunit --filter Algo   # ejecuta cualquier comando
```

Cada lanzamiento reconstruye la imagen (rápido, está cacheada), así que tus
ediciones en el host se reflejan al volver a ejecutar. Atajos equivalentes:
`make php-test`, `make php-review`, `make php-shell`.

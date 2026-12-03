# Gestor de tareas asíncronas

Necesitamos un componente que **ejecute una cola de tareas asíncronas** de forma
controlada. El ejercicio tiene **dos partes**: en la primera construyes un núcleo
sencillo; en la segunda revisas, como senior, una entrega más completa que hizo otra
persona antes de subirla a producción.

Restricción técnica para **todo** el código de este ejercicio (el tuyo y el que
revises): **sin `async`/`await`**: solo Promesas y JavaScript puro, sin librerías de
terceros para la lógica.

---

## Parte 1: Construye el núcleo

Hoy tenemos un intento previo (`src/taskManager.js`) que arranca todas las tareas a la
vez, no respeta ningún orden y no informa de nada útil; si lo ejecutas
(`node src/taskManager.js`) verás que su salida no es la que esperarías de un gestor
serio.

Lo que necesitamos en esta parte:

- **Arregla lo que esté mal** en el código de partida.
- **Limita cuántas tareas corren a la vez** (no lanzarlas todas de golpe).
- Devuelve un **informe** de cómo fue la ejecución: un estado global y, por cada tarea,
  al menos su `name` y su `status` (una tarea que termina bien y una que falla deben
  distinguirse en el informe).

### Forma que debe tener

Para poder probarlo de forma homogénea, esta parte tiene que exponer esta forma. **Los
nombres son fijos**; cómo lo construyes por dentro es cosa tuya:

- Se construye con sus opciones: `new TaskManager({ concurrency })`.
  - `concurrency`: máximo de tareas en marcha a la vez.
- Se encolan tareas con `add(task)`.
- Se lanza con `runAll()`, que devuelve una **promesa que resuelve a un informe**.
- El **informe** tiene un estado global y, por cada tarea, al menos su `name` y su
  `status`. Qué más añadas es cosa tuya.

### Lo que necesitamos de ti (Parte 1)

- El código en `src/taskManager.js`.
- Tus propios tests, y que **no dependan del reloj real** (un test que espera de verdad
  cientos de milisegundos no nos vale). Viven en `spec/` y se ejecutan con `pnpm test`.
- Un documento breve (p. ej. `DECISIONES.md`) con las **decisiones, asunciones y dudas**
  que te han surgido: qué interpretaste cuando esto no lo dejaba claro, y por qué.

---

## Parte 2: Revisa una entrega antes de producción

En `review/` tienes una versión **más completa** del mismo gestor, entregada por una
persona junior del equipo. Además de la concurrencia, añade un **presupuesto de tiempo
para la cola entera** y una **política de error configurable**, y trae **sus propios
tests, que pasan en verde** (`cd review && pnpm install && pnpm test`).

Tu cometido es el de un senior que tiene que **dar el visto bueno antes de subirla a
producción**. Revísala con ese criterio: léela, ejecútala, pruébala como creas
necesario, y decide si la aprobarías tal cual.

### Lo que necesitamos de ti (Parte 2)

Un documento `INFORME-REVISION.md` con:

- Los **problemas** que encuentres, cada uno con su **gravedad** y el impacto que tendría.
- En los puntos donde la entrega haya **tomado una decisión discutible o ambigua**, qué
  **decidirías tú** y por qué.
- Por cada problema, **un test que lo demuestre**. Añádelos en `review/spec/` (junto a
  los que ya hay). Un problema sin un test que lo evidencie es solo una opinión.

No te decimos cuántos problemas hay ni dónde están: eso es justo lo que estamos
evaluando. Que la suite esté en verde no significa que la entrega esté lista.

---

## Cómo ejecutar

```bash
# Parte 1: tu núcleo y tus tests
pnpm install
pnpm test

# Parte 2: la suite de la entrega a revisar (y los tests que tú añadas en review/spec)
cd review
pnpm install
pnpm test
```

### Con Docker (opcional)

Si no quieres instalar Node, usa el entorno Docker del repo: el mismo Node 24
para todo el mundo. Desde la **raíz del repo**:

```bash
./run.sh js test      # Parte 1: tu núcleo y tus tests
./run.sh js review    # Parte 2: la suite de la entrega a revisar
./run.sh js shell     # una shell dentro del entorno (Node 24)
./run.sh js run -- node src/taskManager.js   # ejecuta cualquier comando
```

Cada lanzamiento reconstruye la imagen (rápido, está cacheada), así que tus
ediciones en el host se reflejan al volver a ejecutar. Atajos equivalentes:
`make js-test`, `make js-review`, `make js-shell`.

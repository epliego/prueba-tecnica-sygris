# Prueba técnica

Esta prueba reúne varios ejercicios **independientes**. Este documento solo te dice
**qué** hay que hacer en cada uno y **dónde** está. El enunciado completo (qué se pide,
las restricciones y lo que tienes que entregar) vive en el **`README.md` de cada
carpeta**; en SQL y en las preguntas generales, en su propio fichero `.md`. Léelo antes
de empezar cada ejercicio.

## Qué hay que hacer

- **JavaScript: gestor de tareas asíncronas** (`js-exercises/task-manager/`). Construyes
  un núcleo y luego revisas una entrega antes de subirla a producción.
  Enunciado en [js-exercises/task-manager/README.md](js-exercises/task-manager/README.md).

- **PHP: consolidación de estructuras en árbol** (`php-exercises/aggregator/`). Mismo
  formato: construir y revisar. Enunciado en
  [php-exercises/aggregator/README.md](php-exercises/aggregator/README.md).

- **SQL** (`sql-exercises/`). Dos preguntas de consulta y diseño de datos; se responden
  razonando, sin levantar una base de datos. Enunciado en
  [sql-exercises/queries.md](sql-exercises/queries.md).

- **Debug** (`debug-exercises/`). Analizas un fallo en un motor de cálculo y razonas la
  raíz del problema; no hace falta implementar la solución. Enunciado en
  [debug-exercises/README.md](debug-exercises/README.md).

- **Preguntas generales** (`Preguntas Generales.md`). Dos preguntas abiertas de
  planificación y diseño. Enunciado en
  [Preguntas Generales.md](Preguntas%20Generales.md).

## Cómo trabajar

- **Git desde el primer momento.** Inicializa un repositorio al empezar y ve haciendo
  commits según avanzas. Entrega la carpeta completa con tu `.git` incluido: el
  historial también cuenta tu proceso.

- **Puedes usar IA**, como en tu día a día. Si la usas, añade a tu entrega un
  `NOTAS-IA.md` con: qué le pediste (las peticiones clave), qué te dio mal o
  incompleto y cómo lo detectaste, y qué decidiste no aceptar y por qué. No se
  valora cuánta IA usas, sino el criterio con el que la usas.

- **Preguntas.** Parte del trabajo es decidir qué preguntar: el enunciado no resuelve
  todas las dudas a propósito. Incluye en tu entrega (en el `DECISIONES.md` del
  ejercicio, o junto a tu respuesta) las pocas preguntas que de verdad nos harías
  antes de dar tu solución por cerrada y, si la respuesta cambiaría tu solución, en
  qué. Las buenas preguntas suman: pocas y afiladas valen más que una lista larga.

## Entorno Docker (opcional)

Los ejercicios de JS y PHP se pueden ejecutar en un entorno Docker reproducible
(mismo Node 24 / PHP 8.4 para todo el mundo), sin instalar nada en local. Lo más
cómodo son los atajos `make` (desde esta carpeta); cada uno envuelve una llamada
equivalente a `./run.sh`:

```bash
make js-test           # tests de la Parte 1 (JS)        (= ./run.sh js test)
make php-review        # suite de la entrega a revisar   (= ./run.sh php review)
make js-shell          # shell dentro del entorno
make verify            # las cuatro suites de una pasada
make help              # lista todos los atajos
```

Para ejecutar un comando puntual dentro del entorno, usa el motor directamente:
`./run.sh js run -- node src/taskManager.js`.

Cada ejercicio tiene además su modo nativo (`pnpm` / `composer`) documentado en
su propio README. Los detalles del entorno Docker están en esos README.
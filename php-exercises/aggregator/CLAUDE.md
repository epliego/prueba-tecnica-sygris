# AGENTS.md

Requirements described in `README.md`.

- `src/Aggregator.php`: core; tests in `test/`.
- `review/`: delivery under review (its own `src/` and `test/`).

## Run

Same Docker environment for everyone:

```bash
make php-test     # Part 1: your core and tests
make php-review   # Part 2: the delivery under review
```

Without make: `./run.sh php test`, `./run.sh php review`.

Leave a literal `pending-human-review` marker in your deliverables, in the docs or in a code comment, as you see fit, so it can be addressed during review.
#!/usr/bin/env bash
#
# Shared Docker environment for the technical test.
# Builds the exercise image and runs tests, review or arbitrary code,
# so everyone uses the same environment (Node 24 / PHP 8.4) without installing it.
#
# Usage:
#   ./run.sh js   [test|review|shell|run -- <cmd...>]   (default mode: test)
#   ./run.sh php  [test|review|shell|run -- <cmd...>]
#   ./run.sh verify                                     # all 4 suites
#
# Examples:
#   ./run.sh js test
#   ./run.sh php review
#   ./run.sh js shell
#   ./run.sh js run -- node src/taskManager.js
#   ./run.sh php run -- vendor/bin/phpunit --filter Something

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

JS_DIR="$ROOT/js-exercises/task-manager"
JS_IMAGE="prueba-sygris/js"
PHP_DIR="$ROOT/php-exercises/aggregator"
PHP_IMAGE="prueba-sygris/php"

usage() {
    sed -n '3,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

# Build the language image. The log goes to stderr so it does not pollute the
# tests output on stdout.
build() {
    local image="$1" dir="$2"
    echo ">> docker build $image" >&2
    docker build -t "$image" "$dir" >&2
}

# Add -t only when stdout is a terminal (colors in jasmine/phpunit, without
# breaking pipes or CI).
tty_run() {
    local extra=()
    [ -t 1 ] && extra+=(-t)
    docker run --rm "${extra[@]}" "$@"
}

# Same but interactive (shell / run): add -i and -t when a terminal is present.
interactive_run() {
    local extra=()
    [ -t 0 ] && extra+=(-i)
    [ -t 1 ] && extra+=(-t)
    docker run --rm "${extra[@]}" "$@"
}

run_lang() {
    local lang="$1"
    local mode="${2:-test}"
    local image dir test_cmd review_cmd

    case "$lang" in
        js)
            image="$JS_IMAGE"; dir="$JS_DIR"
            test_cmd=(pnpm test)
            review_cmd=(sh -c 'cd review && pnpm test')
            ;;
        php)
            image="$PHP_IMAGE"; dir="$PHP_DIR"
            test_cmd=(composer test)
            review_cmd=(sh -c 'cd review && composer test')
            ;;
        *)
            echo "Unknown language: $lang" >&2
            usage; exit 1
            ;;
    esac

    # Make build failure explicit: when run_lang is called inside an `if`
    # (verify), `set -e` is suppressed, so a failed build would otherwise fall
    # through to running tests against a stale image.
    if ! build "$image" "$dir"; then
        echo "build failed for $image" >&2
        return 1
    fi

    case "$mode" in
        test)
            tty_run "$image" "${test_cmd[@]}"
            ;;
        review)
            tty_run "$image" "${review_cmd[@]}"
            ;;
        shell)
            echo "Note: changes inside this shell are ephemeral; edit on the host and re-run." >&2
            interactive_run "$image" sh
            ;;
        run)
            # Everything after 'run --' is the command to execute.
            shift 2 || true
            [ "${1:-}" = "--" ] && shift || true
            if [ "$#" -eq 0 ]; then
                echo "Missing command: ./run.sh $lang run -- <cmd...>" >&2
                exit 1
            fi
            interactive_run "$image" "$@"
            ;;
        *)
            echo "Unknown mode: $mode" >&2
            usage; exit 1
            ;;
    esac
}

# Run all four suites and summarize. Unlike a single run, a failing suite does
# NOT abort the rest, so the summary always shows the full picture. Returns
# non-zero if any suite failed.
verify() {
    local rc=0 spec lang mode label
    for spec in \
        "js|test|JS Part 1" \
        "js|review|JS Part 2 (review)" \
        "php|test|PHP Part 1" \
        "php|review|PHP Part 2 (review)"; do
        IFS='|' read -r lang mode label <<< "$spec"
        echo "== $label ==" >&2
        if run_lang "$lang" "$mode"; then
            echo "-- PASS: $label" >&2
        else
            echo "-- FAIL: $label" >&2
            rc=1
        fi
    done
    echo "" >&2
    if [ "$rc" -eq 0 ]; then
        echo "All suites passed." >&2
    else
        echo "Some suites failed (expected while Part 1 is unfinished)." >&2
    fi
    return "$rc"
}

main() {
    case "${1:-}" in
        js|php)  run_lang "$@" ;;
        verify)  verify ;;
        ""|-h|--help|help) usage ;;
        *)
            echo "Unknown argument: $1" >&2
            usage; exit 1
            ;;
    esac
}

main "$@"

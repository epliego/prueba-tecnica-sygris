<?php

declare(strict_types=1);

namespace App;

use stdClass;

/**
 * Consolidates a tree of nodes into a single value.
 *
 * Each node may have:
 *   - value: its own (scalar) value.
 *   - items: children, which may be other nodes (stdClass) or loose values.
 *   - include (bool): whether this level takes part in the consolidation.
 *   - mode (string): how this level is consolidated: 'sum' | 'count' | 'max' | 'concat'.
 *
 * `include` and `mode` are INHERITED from the parent level when the node does not
 * declare them, so each subtree can change its own consolidation mode.
 *
 * Modes:
 *   - sum:    adds up the participating values.
 *   - count:  counts the values that really exist (null / empty string do not count).
 *   - max:    the largest of the participating values.
 *   - concat: concatenates without repeating, keeping first-appearance order.
 *
 * Tolerates re-entrant references (cycles): it does not hang and records each
 * cycle in `Aggregator::cyclesDetected()`.
 */
class Aggregator
{
    /** Default mode when the root declares none. */
    private const DEFAULT_MODE = 'sum';

    private const VALID_MODES = ['sum', 'count', 'max', 'concat'];

    /** Number of cycles (re-entrant references) detected in the last run. */
    private static int $cyclesDetected = 0;

    /**
     * Entry point. Consolidates the tree hanging from $node.
     *
     * @return int|string Numeric for sum/count/max; string for concat.
     */
    public static function aggregate(stdClass $node): int|string
    {
        self::$cyclesDetected = 0;

        $values = [];
        $visited = new \SplObjectStorage();

        $rootMode = self::resolveMode($node, self::DEFAULT_MODE);

        self::collect(
            $node,
            true,
            $rootMode,
            $values,
            $visited,
        );

        return self::consolidate($values, $rootMode);
    }

    /** How many cycles were detected during the last call to aggregate(). */
    public static function cyclesDetected(): int
    {
        return self::$cyclesDetected;
    }

    /**
     * Walks the tree depth-first accumulating the participating values.
     *
     * @param array<int, mixed> $values   Value accumulator (by reference).
     * @param \SplObjectStorage $visited   Nodes in the current branch (cycle detection).
     */
    private static function collect(
        stdClass $node,
        bool $inheritedInclude,
        string $inheritedMode,
        array &$values,
        \SplObjectStorage $visited,
    ): void {
        if ($visited->contains($node)) {
            if ($inheritedInclude) {
                self::$cyclesDetected++;
            }

            return;
        }

        $visited->attach($node);

        $active = self::resolveInclude($node, $inheritedInclude);
        $mode   = self::resolveMode($node, $inheritedMode);

        if ($active && property_exists($node, 'value')) {
            $values[] = $node->value;
        }

        $items = $node->items ?? [];

        foreach ($items as $child) {
            if ($child instanceof stdClass) {
                self::collect(
                    $child,
                    $active,
                    $mode,
                    $values,
                    $visited,
                );

                continue;
            }

            if ($active) {
                $values[] = $child;
            }
        }

        $visited->detach($node);
    }

    /** Resolves `include`, inheriting from the parent when the node does not declare it. */
    private static function resolveInclude(stdClass $node, bool $inherited): bool
    {
        if (!property_exists($node, 'include')) {
            return $inherited;
        }

        return $node->include === true;
    }

    /** Resolves `mode`, inheriting from the parent when the node does not declare it or it is invalid. */
    private static function resolveMode(stdClass $node, string $inherited): string
    {
        if (!property_exists($node, 'mode')) {
            return $inherited;
        }

        $mode = $node->mode;

        if (!in_array($mode, self::VALID_MODES, true)) {
            return $inherited;
        }

        return $mode;
    }

    /**
     * Combines the collected values according to the mode.
     *
     * @param array<int, mixed> $values
     */
    private static function consolidate(array $values, string $mode): int|string
    {
        return match ($mode) {
            'count'  => self::count($values),
            'max'    => self::max($values),
            'concat' => self::concat($values),
            default  => self::sum($values),
        };
    }

    /** @param array<int, mixed> $values */
    private static function sum(array $values): int
    {
        $total = 0;

        foreach ($values as $value) {
            $total += $value;
        }

        return $total;
    }

    /**
     * Counts only the values that really exist: null and empty string do not count.
     *
     * @param array<int, mixed> $values
     */
    private static function count(array $values): int
    {
        $count = 0;

        foreach ($values as $value) {
            if (empty($value)) {
                continue;
            }

            $count++;
        }

        return $count;
    }

    /** @param array<int, mixed> $values */
    private static function max(array $values): int
    {
        if ($values === []) {
            return 0;
        }

        return (int) max($values);
    }

    /**
     * Concatenates without repeating, keeping first-appearance order.
     *
     * @param array<int, mixed> $values
     */
    private static function concat(array $values): string
    {
        $seen   = [];
        $result = '';

        foreach ($values as $value) {
            $piece = (string) $value;

            if (isset($seen[$piece])) {
                continue;
            }

            $seen[$piece] = true;
            $result .= $piece;
        }

        return $result;
    }
}

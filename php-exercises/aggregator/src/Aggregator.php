<?php

declare(strict_types=1);

namespace App;

use SplObjectStorage;
use stdClass;

/**
 * Consolidates a tree of nodes into a single value.
 *
 * Every node may declare:
 *   - value:   its own scalar value.
 *   - items:   children (nested stdClass nodes or loose scalar values).
 *   - include: whether this level takes part in the consolidation.
 *   - mode:    how the whole consolidation is combined:
 *              'sum' | 'count' | 'max' | 'concat'.
 *
 * `include` is inherited by descendants that do not declare it. `mode` is read
 * from the root and applies to the complete consolidation (per-subtree modes
 * are a later exercise, not part of this core).
 *
 * Cycles (a node pointing back to an ancestor) are never followed; every cycle
 * is recorded, even when it happens inside an excluded branch.
 *
 * pending-human-review: confirm the public cycle-inspection API expected by
 * the rest of the system (`cyclesDetected()` / `detectedCycles()`).
 */
class Aggregator
{
    private const DEFAULT_MODE = 'sum';

    private const VALID_MODES = ['sum', 'count', 'max', 'concat'];

    /** @var list<array{node: int}> Cycles found during the last aggregate() call. */
    private static array $cycles = [];

    /**
     * Consolidates the tree hanging from $node.
     *
     * @return int|string Numeric for sum/count/max, string for concat.
     */
    public static function aggregate(stdClass $node): int|string
    {
        self::$cycles = [];

        $mode   = self::resolveRootMode($node);
        $values = [];
        $path   = new SplObjectStorage();

        self::collect($node, true, $values, $path);

        return self::consolidate($values, $mode);
    }

    /** Number of cycles detected during the last aggregate() call. */
    public static function cyclesDetected(): int
    {
        return count(self::$cycles);
    }

    /**
     * Detail of every cycle detected during the last aggregate() call.
     *
     * @return list<array{node: int}>
     */
    public static function detectedCycles(): array
    {
        return self::$cycles;
    }

    /**
     * Depth-first walk that collects the values that take part in the result.
     *
     * @param array<int, mixed> $values
     * @param SplObjectStorage  $path   Nodes in the current branch (cycle detection).
     */
    private static function collect(
        stdClass $node,
        bool $inheritedInclude,
        array &$values,
        SplObjectStorage $path,
    ): void {
        if ($path->contains($node)) {
            self::$cycles[] = ['node' => spl_object_id($node)];

            return;
        }

        $path->attach($node);

        $active = self::resolveInclude($node, $inheritedInclude);

        if ($active && property_exists($node, 'value')) {
            $values[] = $node->value;
        }

        $items = $node->items ?? [];

        foreach ($items as $child) {
            if ($child instanceof stdClass) {
                self::collect($child, $active, $values, $path);

                continue;
            }

            if ($active) {
                $values[] = $child;
            }
        }

        $path->detach($node);
    }

    /** Resolves `include`, inheriting from the parent when the node does not declare it. */
    private static function resolveInclude(stdClass $node, bool $inherited): bool
    {
        if (!property_exists($node, 'include')) {
            return $inherited;
        }

        return $node->include === true;
    }

    /** Reads the consolidation mode from the root, falling back to the default. */
    private static function resolveRootMode(stdClass $node): string
    {
        if (!property_exists($node, 'mode')) {
            return self::DEFAULT_MODE;
        }

        $mode = $node->mode;

        return in_array($mode, self::VALID_MODES, true) ? $mode : self::DEFAULT_MODE;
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
            if (is_numeric($value)) {
                $total += (int) $value;
            }
        }

        return $total;
    }

    /**
     * Counts only the values that really exist: null and empty string do not
     * count. Zero, '0' and false are legitimate values and do count.
     *
     * @param array<int, mixed> $values
     */
    private static function count(array $values): int
    {
        $count = 0;

        foreach ($values as $value) {
            if ($value === null || $value === '') {
                continue;
            }

            $count++;
        }

        return $count;
    }

    /** @param array<int, mixed> $values */
    private static function max(array $values): int
    {
        $numeric = array_values(array_filter($values, static fn (mixed $value): bool => is_numeric($value)));

        if ($numeric === []) {
            return 0;
        }

        return (int) max($numeric);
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

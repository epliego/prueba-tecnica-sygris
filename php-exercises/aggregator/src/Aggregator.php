<?php

namespace App;

use stdClass;

/*
 * Legacy aggregation helper. It only knows how to "sum" and is known to return
 * wrong results. See the README for what the business needs from it.
 */

class Aggregator
{
    public static function aggregate(stdClass $node, bool $inherited = false): int
    {
        $total = 0;
        $active = isset($node->include) && $node->include === true || $inherited;

        $items = $node->items ?? [];

        foreach ($items as $child) {
            if ($child instanceof stdClass) {
                $total += self::aggregate($child, $active);
            } else {
                if ($active) {
                    $total += $child;
                }
            }
        }

        if ($active && isset($node->value)) {
            $total += $node->value;
        }

        return $total;
    }
}

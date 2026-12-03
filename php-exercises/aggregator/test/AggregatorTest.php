<?php

declare(strict_types=1);

namespace App\Test;

use App\Aggregator;
use PHPUnit\Framework\TestCase;
use stdClass;

/**
 * Tests that ship with the module.
 */
final class AggregatorTest extends TestCase
{
    public function testTheInputNodeIsNotMutated(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'value'   => 5,
            'items'   => [],
        ];

        Aggregator::aggregate($node);

        $this->assertSame(5, $node->value);
        $this->assertSame('sum', $node->mode);
    }

    public function testAggregatingTheSameNodeTwiceGivesTheSameResult(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'value'   => 5,
            'items'   => [],
        ];

        $first  = Aggregator::aggregate($node);
        $second = Aggregator::aggregate($node);

        $this->assertSame($first, $second);
    }
}

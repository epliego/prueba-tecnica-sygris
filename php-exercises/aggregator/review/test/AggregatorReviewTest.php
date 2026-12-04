<?php

declare(strict_types=1);

namespace App\Test;

use App\Aggregator;
use InvalidArgumentException;
use PHPUnit\Framework\TestCase;
use stdClass;

/**
 * Tests added during the production review.
 *
 * Each test documents a defect or a debatable decision found in the delivery.
 * They are expected to fail against the reviewed implementation: a review
 * finding without a failing test is just an opinion.
 */
final class AggregatorReviewTest extends TestCase
{
    // --- Finding 1: per-subtree mode is resolved but never applied ---

    public function testSubtreeModeIsAppliedBeforeCombiningWithTheParent(): void
    {
        // Root sums; the subtree consolidates its own values with max.
        // Correct result: 10 + max(7, 3) = 17.
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['value' => 10],
                (object) ['mode' => 'max', 'items' => [
                    (object) ['value' => 7],
                    (object) ['value' => 3],
                ]],
            ],
        ];

        $this->assertSame(17, Aggregator::aggregate($node));
    }

    public function testSubtreeCountModeProducesOneValueForTheParent(): void
    {
        // Root sums; the subtree counts its three values, so it contributes 3.
        // Correct result: 10 + 3 = 13.
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['value' => 10],
                (object) ['mode' => 'count', 'items' => [
                    (object) ['value' => 5],
                    (object) ['value' => 5],
                    (object) ['value' => 5],
                ]],
            ],
        ];

        $this->assertSame(13, Aggregator::aggregate($node));
    }

    // --- Finding 2: cycles inside excluded branches are silently ignored ---

    public function testCycleInsideExcludedBranchIsRecorded(): void
    {
        $node = (object) ['include' => false, 'mode' => 'sum', 'value' => 5];
        $node->items = [$node];

        $result = Aggregator::aggregate($node);

        $this->assertSame(0, $result);
        $this->assertSame(1, Aggregator::cyclesDetected());
    }

    public function testCycleInsideExcludedSubtreeIsRecorded(): void
    {
        $root = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['include' => false, 'items' => [
                    (object) ['value' => 1],
                ]],
            ],
        ];

        $cycled = $root->items[0]->items[0];
        $cycled->items = [$cycled];

        $result = Aggregator::aggregate($root);

        $this->assertSame(0, $result);
        $this->assertSame(1, Aggregator::cyclesDetected());
    }

    // --- Finding 3: count uses empty(), so real zero values are dropped ---

    public function testCountTreatsZeroAndZeroStringAsRealValues(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'count',
            'items'   => [
                (object) ['value' => 0],
                (object) ['value' => '0'],
                (object) ['value' => 1],
                (object) ['value' => ''],
                (object) ['value' => null],
            ],
        ];

        // 0, '0' and 1 are real values; only '' and null are empty.
        $this->assertSame(3, Aggregator::aggregate($node));
    }

    // --- Finding 4: max truncates decimal values ---

    public function testMaxDoesNotTruncateDecimalValues(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'max',
            'items'   => [
                (object) ['value' => 2.5],
                (object) ['value' => 1.9],
            ],
        ];

        $this->assertSame(2.5, Aggregator::aggregate($node));
    }

    // --- Finding 5: sum crashes on the empty values that count already tolerates ---

    public function testSumIgnoresNullAndEmptyValuesInsteadOfCrashing(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['value' => 1],
                (object) ['value' => null],
                (object) ['value' => ''],
                (object) ['value' => 2],
            ],
        ];

        $this->assertSame(3, Aggregator::aggregate($node));
    }

    // --- Finding 6: an unknown mode silently changes the business rule ---

    public function testUnknownModeIsRejectedInsteadOfSilentlyFallingBack(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'maximum',
            'items'   => [
                (object) ['value' => 1],
                (object) ['value' => 2],
            ],
        ];

        $this->expectException(InvalidArgumentException::class);

        Aggregator::aggregate($node);
    }
}

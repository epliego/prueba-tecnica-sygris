<?php

declare(strict_types=1);

namespace App\Test;

use App\Aggregator;
use PHPUnit\Framework\TestCase;
use stdClass;

/**
 * Tests for the hierarchical consolidator.
 */
final class AggregatorTest extends TestCase
{
    // --- Invariants that already shipped with the module ---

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

    // --- The "known good" case from the README ---

    public function testKnownGoodExampleFromReadmeReturns29(): void
    {
        $root = (object) [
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

        $this->assertSame(29, Aggregator::aggregate($root));
    }

    // --- include: inheritance and exclusion ---

    public function testRootWithoutIncludeParticipatesByDefault(): void
    {
        $node = (object) [
            'mode'  => 'sum',
            'value' => 10,
        ];

        $this->assertSame(10, Aggregator::aggregate($node));
    }

    public function testIncludeFalseAtRootExcludesEverything(): void
    {
        $node = (object) [
            'include' => false,
            'value'   => 10,
            'items'   => [
                (object) ['value' => 5],
            ],
        ];

        $this->assertSame(0, Aggregator::aggregate($node));
    }

    public function testIncludeIsInheritedFromParent(): void
    {
        $node = (object) [
            'include' => true,
            'items'   => [
                (object) ['items' => [
                    (object) ['value' => 3],
                    (object) ['value' => 4],
                ]],
            ],
        ];

        $this->assertSame(7, Aggregator::aggregate($node));
    }

    public function testChildCanReactivateAfterExcludedParentBranch(): void
    {
        $node = (object) [
            'include' => true,
            'items'   => [
                (object) ['include' => false, 'items' => [
                    (object) ['value' => 100],
                    (object) ['include' => true, 'value' => 9],
                ]],
            ],
        ];

        // 100 out (its level does not take part); 9 in (re-enables include).
        $this->assertSame(9, Aggregator::aggregate($node));
    }

    public function testLooseScalarValuesInItemsAreAggregated(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [1, 2, 3],
        ];

        $this->assertSame(6, Aggregator::aggregate($node));
    }

    // --- mode: sum ---

    public function testSumIsDefaultModeWhenRootDeclaresNone(): void
    {
        $node = (object) [
            'include' => true,
            'items'   => [
                (object) ['value' => 2],
                (object) ['value' => 3],
            ],
        ];

        $this->assertSame(5, Aggregator::aggregate($node));
    }

    // --- mode: count ---

    public function testCountCountsParticipatingValues(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'count',
            'items'   => [
                (object) ['value' => 10],
                (object) ['value' => 20],
                (object) ['value' => 30],
            ],
        ];

        $this->assertSame(3, Aggregator::aggregate($node));
    }

    public function testCountIgnoresNullAndEmptyValues(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'count',
            'value'   => 1,
            'items'   => [
                (object) ['value' => null],
                (object) ['value' => ''],
                (object) ['value' => 'x'],
            ],
        ];

        // Counted: 1 (root) and 'x'. Not counted: null nor ''.
        $this->assertSame(2, Aggregator::aggregate($node));
    }

    // --- mode: max ---

    public function testMaxReturnsLargestParticipatingValue(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'max',
            'items'   => [
                (object) ['value' => 4],
                (object) ['value' => 42],
                (object) ['value' => 7],
            ],
        ];

        $this->assertSame(42, Aggregator::aggregate($node));
    }

    public function testMaxWithNoValuesReturnsZero(): void
    {
        $node = (object) [
            'include' => false,
            'mode'    => 'max',
            'value'   => 99,
        ];

        $this->assertSame(0, Aggregator::aggregate($node));
    }

    // --- mode: concat ---

    public function testConcatJoinsValuesInOrder(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'concat',
            'items'   => [
                (object) ['value' => 'a'],
                (object) ['value' => 'b'],
                (object) ['value' => 'c'],
            ],
        ];

        $this->assertSame('abc', Aggregator::aggregate($node));
    }

    public function testConcatDeduplicatesPreservingFirstAppearanceOrder(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'concat',
            'items'   => [
                (object) ['value' => 'a'],
                (object) ['value' => 'b'],
                (object) ['value' => 'a'],
                (object) ['value' => 'c'],
                (object) ['value' => 'b'],
            ],
        ];

        $this->assertSame('abc', Aggregator::aggregate($node));
    }

    public function testConcatDeduplicatesNumericValues(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'concat',
            'items'   => [
                (object) ['value' => 1],
                (object) ['value' => 2],
                (object) ['value' => 1],
                (object) ['value' => 3],
            ],
        ];

        // The second 1 is not repeated; first-appearance order is kept.
        $this->assertSame('123', Aggregator::aggregate($node));
    }

    // --- mode: inheritance and per-subtree mode ---

    public function testModeIsInheritedFromParent(): void
    {
        $node = (object) [
            'include' => true,
            'mode'    => 'concat',
            'items'   => [
                (object) ['items' => [
                    (object) ['value' => 'x'],
                    (object) ['value' => 'y'],
                ]],
            ],
        ];

        $this->assertSame('xy', Aggregator::aggregate($node));
    }

    public function testASubtreeCanDeclareItsOwnMode(): void
    {
        // The root sums; a subtree declares its own mode (max).
        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['value' => 10],
                (object) ['mode' => 'max', 'items' => [
                    (object) ['value' => 7],
                ]],
            ],
        ];

        $this->assertSame(17, Aggregator::aggregate($node));
    }

    // --- Cycles / re-entrant references ---

    public function testCyclicReferenceDoesNotHangAndIsRecorded(): void
    {
        $a = (object) ['include' => true, 'mode' => 'sum', 'value' => 1];
        $b = (object) ['value' => 2];

        $a->items = [$b];
        $b->items = [$a]; // cycle: b -> a -> b ...

        $result = Aggregator::aggregate($a);

        // a (1) and b (2) are visited once; the second encounter of 'a' is a cycle.
        $this->assertSame(3, $result);
        $this->assertSame(1, Aggregator::cyclesDetected());
    }

    public function testSelfReferenceIsDetectedAsCycle(): void
    {
        $node = (object) ['include' => true, 'mode' => 'sum', 'value' => 5];
        $node->items = [$node];

        $result = Aggregator::aggregate($node);

        $this->assertSame(5, $result);
        $this->assertSame(1, Aggregator::cyclesDetected());
    }

    public function testCyclesDetectedResetsBetweenRuns(): void
    {
        $node = (object) ['include' => true, 'value' => 5];
        $node->items = [$node];
        Aggregator::aggregate($node);
        $this->assertSame(1, Aggregator::cyclesDetected());

        $clean = (object) ['include' => true, 'value' => 1];
        Aggregator::aggregate($clean);
        $this->assertSame(0, Aggregator::cyclesDetected());
    }

    public function testSharedNonCyclicReferenceIsNotACycle(): void
    {
        // The same node referenced twice in sibling branches (DAG) is NOT a cycle.
        $shared = (object) ['value' => 10];

        $node = (object) [
            'include' => true,
            'mode'    => 'sum',
            'items'   => [
                (object) ['items' => [$shared]],
                (object) ['items' => [$shared]],
            ],
        ];

        $result = Aggregator::aggregate($node);

        // The shared node is counted in each branch (visited in different branches).
        $this->assertSame(20, $result);
        $this->assertSame(0, Aggregator::cyclesDetected());
    }
}

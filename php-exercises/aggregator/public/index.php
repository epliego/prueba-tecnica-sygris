<?php
require __DIR__ . '/../vendor/autoload.php';

//$node = (object) [
//    'include' => true,
//    'mode'    => 'sum',
//    'items'   => [(object) ['value' => 1], (object) ['value' => 2]],
//];
$node = (object) [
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
// Esperamos 29 (1 + 2 + 5 + 6 + 7 + 8). El 3 y el 4 quedan fuera porque su nivel
// no participa.

header('Content-Type: application/json');
echo json_encode(['result' => App\Aggregator::aggregate($node)]);

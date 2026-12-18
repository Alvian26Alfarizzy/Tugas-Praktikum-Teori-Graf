"""
Unit Test Suite untuk LMIS Solver (Teori Graf)
Memverifikasi kebenaran algoritma DAG Longest Path, Pohon LMIS,
dan konsistensi terhadap Patience Sorting O(n log n).
"""

import random
import unittest

from lmis_solver import (
    LMISGraphSolver,
    parse_sequence,
    solve_patience_sorting,
)


class TestLMISSolver(unittest.TestCase):
    def test_classic_teori_graf_example(self) -> None:
        seq = [4, 1, 13, 7, 0, 2, 8, 11, 3]
        solver = LMISGraphSolver(seq, strict=True)
        res = solver.solve_dag()

        self.assertEqual(res.max_length, 4)
        self.assertEqual(res.total_optimal_count, 4)
        expected = [
            [4, 7, 8, 11],
            [1, 7, 8, 11],
            [1, 2, 8, 11],
            [0, 2, 8, 11],
        ]
        self.assertEqual(res.subsequences, expected)

    def test_empty_and_single_element(self) -> None:
        res_empty = LMISGraphSolver([]).solve_dag()
        self.assertEqual(res_empty.max_length, 0)
        self.assertEqual(res_empty.subsequences, [])

        res_single = LMISGraphSolver([42]).solve_dag()
        self.assertEqual(res_single.max_length, 1)
        self.assertEqual(res_single.subsequences, [[42]])

    def test_strictly_decreasing(self) -> None:
        seq = [9, 7, 5, 3, 1]
        res = LMISGraphSolver(seq, strict=True).solve_dag()
        self.assertEqual(res.max_length, 1)
        self.assertEqual(res.total_optimal_count, 5)
        self.assertEqual(res.edge_count, 0)

    def test_all_identical_strict_vs_non_decreasing(self) -> None:
        seq = [5, 5, 5, 5]
        res_strict = LMISGraphSolver(seq, strict=True).solve_dag()
        self.assertEqual(res_strict.max_length, 1)
        self.assertEqual(res_strict.total_optimal_count, 4)

        res_non_dec = LMISGraphSolver(seq, strict=False).solve_dag()
        self.assertEqual(res_non_dec.max_length, 4)
        self.assertEqual(res_non_dec.subsequences, [[5, 5, 5, 5]])

    def test_negative_and_float_numbers(self) -> None:
        seq = [-3.5, -1.2, -1.2, -4.0, 0.0, 1.1, 2.5]
        res_strict = LMISGraphSolver(seq, strict=True).solve_dag()
        self.assertEqual(res_strict.max_length, 5)
        for sub in res_strict.subsequences:
            self.assertTrue(all(sub[i] < sub[i + 1] for i in range(len(sub) - 1)))

        res_non_dec = LMISGraphSolver(seq, strict=False).solve_dag()
        self.assertEqual(res_non_dec.max_length, 6)
        for sub in res_non_dec.subsequences:
            self.assertTrue(all(sub[i] <= sub[i + 1] for i in range(len(sub) - 1)))

    def test_tree_construction_matches_max_depth(self) -> None:
        seq = [4, 1, 13, 7, 0, 2, 8, 11, 3]
        solver = LMISGraphSolver(seq, strict=True)
        root, truncated = solver.build_lmis_tree(max_nodes=500)
        self.assertFalse(truncated)

        def max_depth(node) -> int:
            if not node.children:
                return node.depth
            return max(max_depth(c) for c in node.children)

        self.assertEqual(max_depth(root), 4)

    def test_randomized_cross_validation_dag_vs_patience(self) -> None:
        rng = random.Random(2026)
        for strict in (True, False):
            for _ in range(50):
                n = rng.randint(1, 35)
                seq = [rng.randint(-15, 15) for _ in range(n)]
                dag_res = LMISGraphSolver(seq, strict=strict).solve_dag(max_paths=20)
                p_len, p_sub, p_idx, _ = solve_patience_sorting(seq, strict=strict)

                self.assertEqual(dag_res.max_length, p_len)
                # Pastikan subsequence hasil Patience Sorting valid
                self.assertEqual([seq[i] for i in p_idx], p_sub)
                self.assertTrue(all(p_idx[k] < p_idx[k + 1] for k in range(len(p_idx) - 1)))
                if strict:
                    self.assertTrue(all(p_sub[k] < p_sub[k + 1] for k in range(len(p_sub) - 1)))
                else:
                    self.assertTrue(all(p_sub[k] <= p_sub[k + 1] for k in range(len(p_sub) - 1)))

    def test_parse_sequence(self) -> None:
        self.assertEqual(parse_sequence("4, 1, 13; 7\n0\t2.5"), [4, 1, 13, 7, 0, 2.5])
        with self.assertRaises(ValueError):
            parse_sequence("1, 2, abc, 4")


if __name__ == "__main__":
    unittest.main()

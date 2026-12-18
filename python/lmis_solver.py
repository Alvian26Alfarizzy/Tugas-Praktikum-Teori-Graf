"""
LMIS Solver — Largest Monotonically Increasing Subsequence (Teori Graf)
Kelompok 4 - Tugas Praktikum 1 Teori Graf

Memodelkan permasalahan Largest Monotonically Increasing Subsequence (LMIS)
menggunakan pendekatan Teori Graf:
1. Directed Acyclic Graph (DAG):
   - Simpul (V) = indeks elemen barisan {0, 1, ..., n-1}
   - Sisi berarah (i -> j) ada jika i < j dan a[i] < a[j] (strict) atau a[i] <= a[j] (non-decreasing)
   - LMIS ekuivalen dengan Longest Path (Lintasan Terpanjang) pada DAG tersebut.
2. Pohon LMIS (LMIS Tree):
   - Konstruksi pohon berakar yang merepresentasikan seluruh cabang subsequence menaik
     dari simpul akar virtual (ROOT) hingga daun terdalam.
3. Patience Sorting + Binary Search (O(n log n)):
   - Digunakan sebagai pembanding efisiensi algoritma untuk barisan berukuran besar.
"""

from __future__ import annotations

import bisect
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple, Union

Number = Union[int, float]


@dataclass
class TreeNode:
    """Representasi simpul pada Pohon LMIS."""
    index: int  # -1 untuk ROOT virtual
    value: Optional[Number]
    depth: int
    children: List["TreeNode"] = field(default_factory=list)


@dataclass
class LMISResult:
    """Hasil lengkap penyelesaian permasalahan LMIS."""
    sequence: List[Number]
    strict: bool
    max_length: int
    total_optimal_count: int
    subsequences: List[List[Number]]
    subsequence_indices: List[List[int]]
    truncated: bool
    dp_lengths: List[int]
    dag_edges: List[Tuple[int, int]]
    node_count: int
    edge_count: int
    execution_time_ms: float
    algorithm: str


class LMISGraphSolver:
    """
    Penyelesai LMIS berbasis Directed Acyclic Graph (DAG) dan Pohon LMIS.
    """

    def __init__(self, sequence: Sequence[Number], strict: bool = True) -> None:
        self.sequence: List[Number] = list(sequence)
        self.strict: bool = strict
        self.n: int = len(self.sequence)
        self.adj: Dict[int, List[int]] = {i: [] for i in range(self.n)}
        self.rev_adj: Dict[int, List[int]] = {i: [] for i in range(self.n)}
        self.edges: List[Tuple[int, int]] = []
        self._build_dag()

    def _can_connect(self, a: Number, b: Number) -> bool:
        return a < b if self.strict else a <= b

    def _build_dag(self) -> None:
        """
        Membangun DAG G = (V, E) di mana sisi (i -> j) ada jika i < j
        dan memenuhi relasi monotonik menaik.
        Karena i < j untuk setiap sisi, urutan indeks 0..n-1 otomatis
        merupakan Topological Order yang valid.
        """
        for i in range(self.n):
            for j in range(i + 1, self.n):
                if self._can_connect(self.sequence[i], self.sequence[j]):
                    self.adj[i].append(j)
                    self.rev_adj[j].append(i)
                    self.edges.append((i, j))

    def solve_dag(self, max_paths: int = 100) -> LMISResult:
        """
        Menyelesaikan LMIS dengan mencari Longest Path pada DAG
        menggunakan Dynamic Programming sepanjang Topological Order.
        Kompleksitas waktu: O(n^2) untuk pembangunan DAG & DP.
        """
        t0 = time.perf_counter()

        if self.n == 0:
            elapsed = (time.perf_counter() - t0) * 1000
            return LMISResult(
                sequence=[],
                strict=self.strict,
                max_length=0,
                total_optimal_count=0,
                subsequences=[],
                subsequence_indices=[],
                truncated=False,
                dp_lengths=[],
                dag_edges=[],
                node_count=0,
                edge_count=0,
                execution_time_ms=elapsed,
                algorithm="DAG Longest Path (O(n^2))",
            )

        # dp[j] = panjang lintasan terpanjang yang berakhir di simpul j
        # count[j] = jumlah lintasan terpanjang yang berakhir di simpul j
        # parents[j] = daftar pendahulu i pada DAG yang mencapai dp[j] optimal
        dp = [1] * self.n
        count = [1] * self.n
        parents: List[List[int]] = [[] for _ in range(self.n)]

        for j in range(self.n):
            for i in self.rev_adj[j]:
                cand = dp[i] + 1
                if cand > dp[j]:
                    dp[j] = cand
                    count[j] = count[i]
                    parents[j] = [i]
                elif cand == dp[j]:
                    count[j] += count[i]
                    parents[j].append(i)

        max_len = max(dp)
        end_nodes = [i for i in range(self.n) if dp[i] == max_len]
        total_optimal = sum(count[i] for i in end_nodes)

        # Rekonstruksi semua (hingga max_paths) lintasan terpanjang via DFS
        paths_indices: List[List[int]] = []
        truncated = False

        def backtrack(node: int, current_rev: List[int]) -> None:
            nonlocal truncated
            if len(paths_indices) >= max_paths:
                truncated = True
                return
            if not parents[node]:
                paths_indices.append(list(reversed(current_rev)))
                return
            for p in parents[node]:
                current_rev.append(p)
                backtrack(p, current_rev)
                current_rev.pop()
                if len(paths_indices) >= max_paths:
                    truncated = True
                    return

        for end_node in end_nodes:
            backtrack(end_node, [end_node])
            if len(paths_indices) >= max_paths:
                break

        if total_optimal > len(paths_indices):
            truncated = True

        # Urutkan lintasan secara leksikografis berdasarkan indeks
        paths_indices.sort()
        subsequences = [[self.sequence[idx] for idx in path] for path in paths_indices]

        elapsed = (time.perf_counter() - t0) * 1000
        return LMISResult(
            sequence=list(self.sequence),
            strict=self.strict,
            max_length=max_len,
            total_optimal_count=total_optimal,
            subsequences=subsequences,
            subsequence_indices=paths_indices,
            truncated=truncated,
            dp_lengths=dp,
            dag_edges=list(self.edges),
            node_count=self.n,
            edge_count=len(self.edges),
            execution_time_ms=elapsed,
            algorithm="DAG Longest Path (O(n^2))",
        )

    def build_lmis_tree(self, max_nodes: int = 500) -> Tuple[TreeNode, bool]:
        """
        Membangun Pohon LMIS (berakar di simpul virtual ROOT) seperti pada
        materi Teori Graf. Setiap lintasan dari ROOT ke sebuah simpul
        merepresentasikan suatu monotonically increasing subsequence.

        Returns:
            (root_node, truncated): akar pohon dan penanda apakah pohon dipotong
            karena melebihi batas max_nodes.
        """
        root = TreeNode(index=-1, value=None, depth=0)
        created = 1
        truncated = False

        def expand(parent: TreeNode) -> None:
            nonlocal created, truncated
            if parent.index == -1:
                candidates = list(range(self.n))
            else:
                candidates = self.adj[parent.index]

            for nxt in candidates:
                if created >= max_nodes:
                    truncated = True
                    return
                child = TreeNode(
                    index=nxt,
                    value=self.sequence[nxt],
                    depth=parent.depth + 1,
                )
                parent.children.append(child)
                created += 1
                expand(child)

        expand(root)
        return root, truncated

    def format_ascii_tree(self, max_nodes: int = 200) -> str:
        """Menghasilkan visualisasi ASCII dari Pohon LMIS."""
        root, truncated = self.build_lmis_tree(max_nodes=max_nodes)
        lines: List[str] = ["ROOT"]

        def dfs(node: TreeNode, prefix: str) -> None:
            for idx, child in enumerate(node.children):
                is_last = idx == len(node.children) - 1
                branch = "└── " if is_last else "├── "
                lines.append(f"{prefix}{branch}{_fmt_num(child.value)} [idx={child.index}]")
                next_prefix = prefix + ("    " if is_last else "│   ")
                dfs(child, next_prefix)

        dfs(root, "")
        if truncated:
            lines.append(f"... (pohon dibatasi hingga {max_nodes} simpul agar tetap terbaca)")
        return "\n".join(lines)

    def format_dag_summary(self) -> str:
        """Menghasilkan representasi daftar ketetanggaan (adjacency list) DAG."""
        lines: List[str] = [
            f"Graf Berarah Asiklik (DAG): |V| = {self.n}, |E| = {len(self.edges)}"
        ]
        for i in range(self.n):
            neighbors = [f"{_fmt_num(self.sequence[j])}[{j}]" for j in self.adj[i]]
            rhs = ", ".join(neighbors) if neighbors else "(tidak ada sisi keluar)"
            lines.append(f"  v{i} ({_fmt_num(self.sequence[i])}) -> {rhs}")
        return "\n".join(lines)


def solve_patience_sorting(
    sequence: Sequence[Number], strict: bool = True
) -> Tuple[int, List[Number], List[int], float]:
    """
    Menyelesaikan LMIS dengan algoritma Patience Sorting + Binary Search
    dalam kompleksitas waktu O(n log n).

    Returns:
        (max_length, one_optimal_subsequence, one_optimal_indices, execution_time_ms)
    """
    t0 = time.perf_counter()
    seq = list(sequence)
    n = len(seq)
    if n == 0:
        return 0, [], [], (time.perf_counter() - t0) * 1000

    tails_val: List[Number] = []
    tails_idx: List[int] = []
    prev_idx: List[int] = [-1] * n

    for i, x in enumerate(seq):
        if strict:
            pos = bisect.bisect_left(tails_val, x)
        else:
            pos = bisect.bisect_right(tails_val, x)

        if pos == len(tails_val):
            tails_val.append(x)
            tails_idx.append(i)
        else:
            tails_val[pos] = x
            tails_idx[pos] = i

        if pos > 0:
            prev_idx[i] = tails_idx[pos - 1]

    # Rekonstruksi satu subsequence optimal
    indices: List[int] = []
    curr = tails_idx[-1]
    while curr != -1:
        indices.append(curr)
        curr = prev_idx[curr]
    indices.reverse()

    subseq = [seq[i] for i in indices]
    elapsed = (time.perf_counter() - t0) * 1000
    return len(subseq), subseq, indices, elapsed


def parse_sequence(raw: str) -> List[Number]:
    """
    Mem-parsing string input menjadi list angka (int atau float).
    Mendukung pemisah spasi, koma, titik koma, tab, atau baris baru.
    """
    cleaned = raw.replace(",", " ").replace(";", " ").replace("\n", " ").replace("\t", " ")
    tokens = [tok.strip() for tok in cleaned.split() if tok.strip()]
    result: List[Number] = []
    for tok in tokens:
        try:
            val_float = float(tok)
        except ValueError as exc:
            raise ValueError(f"Token tidak valid (bukan angka): '{tok}'") from exc
        if val_float.is_integer() and "." not in tok and "e" not in tok.lower():
            result.append(int(tok))
        else:
            result.append(val_float)
    return result


def _fmt_num(val: Optional[Number]) -> str:
    if val is None:
        return "ROOT"
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)

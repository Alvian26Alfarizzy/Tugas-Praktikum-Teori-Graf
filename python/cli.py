"""
CLI Interaktif & Argumen Baris Perintah — LMIS Solver (Teori Graf)
Kelompok 4 - Tugas Praktikum 1 Teori Graf

Penggunaan langsung:
    python python/cli.py
    python python/cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3" --show-dag --show-tree --benchmark
    python python/cli.py --file examples/classic_teori_graf.txt --mode strict --export hasil.json
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import List, Optional

from lmis_solver import (
    LMISGraphSolver,
    LMISResult,
    Number,
    parse_sequence,
    solve_patience_sorting,
)

PRESETS = {
    "1": ("Contoh Klasik Teori Graf (hal. 3)", [4, 1, 13, 7, 0, 2, 8, 11, 3]),
    "2": ("Barisan Menengah (9 elemen)", [10, 22, 9, 33, 21, 50, 41, 60, 80]),
    "3": ("Banyak Cabang Optimal", [3, 1, 4, 2, 5, 3, 6]),
    "4": ("Elemen Negatif & Duplikat", [-5, -1, -1, 0, -2, 3, 3, 7, 2]),
    "5": ("Barisan Menurun Penuh (Worst-case)", [9, 7, 5, 3, 1]),
}


def print_banner() -> None:
    print("=" * 68)
    print("  LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS) - TEORI GRAF")
    print("  Kelompok 4: Dheva Alvian A. E | Mhd Ravy | Ahmad Zaidaan")
    print("=" * 68)


def print_result(
    result: LMISResult,
    solver: LMISGraphSolver,
    show_dag: bool = False,
    show_tree: bool = False,
    benchmark: bool = False,
) -> None:
    mode_label = "Strictly Increasing (a[i] < a[j])" if result.strict else "Non-Decreasing (a[i] <= a[j])"
    print("\n--- HASIL ANALISIS LMIS ---")
    print(f"Barisan input       : {result.sequence} (n = {len(result.sequence)})")
    print(f"Mode relasi         : {mode_label}")
    print(f"Ukuran DAG          : |V| = {result.node_count} simpul, |E| = {result.edge_count} sisi berarah")
    print(f"Panjang LMIS maks   : {result.max_length}")
    print(f"Jumlah solusi LMIS  : {result.total_optimal_count}")
    print(f"Tabel DP (panjang)  : {result.dp_lengths}")
    print(f"Waktu eksekusi DAG  : {result.execution_time_ms:.4f} ms")

    if result.subsequences:
        print("\nDaftar Largest Monotonically Increasing Subsequence:")
        for idx, (seq, pos) in enumerate(zip(result.subsequences, result.subsequence_indices), start=1):
            print(f"  {idx:>2}. {seq}   (indeks: {pos})")
        if result.truncated:
            print(f"  ... (menampilkan {len(result.subsequences)} dari total {result.total_optimal_count} solusi)")
    else:
        print("\n(Barisan kosong — tidak ada subsequence)")

    if benchmark:
        p_len, p_subseq, p_idx, p_ms = solve_patience_sorting(result.sequence, strict=result.strict)
        print("\n--- PERBANDINGAN ALGORITMA (BENCHMARK) ---")
        print(f"1. DAG Longest Path   O(n^2)      : panjang = {result.max_length}, waktu = {result.execution_time_ms:.4f} ms")
        print(f"2. Patience Sorting   O(n log n)  : panjang = {p_len}, waktu = {p_ms:.4f} ms")
        print(f"   Contoh output Patience Sorting : {p_subseq} (indeks: {p_idx})")
        status = "COCOK" if p_len == result.max_length else "TIDAK COCOK"
        print(f"   Verifikasi konsistensi         : {status}")

    if show_dag:
        print("\n--- REPRESENTASI DAG (ADJACENCY LIST) ---")
        print(solver.format_dag_summary())

    if show_tree:
        print("\n--- VISUALISASI POHON LMIS (ASCII) ---")
        if len(result.sequence) > 15:
            print("(Catatan: barisan cukup panjang, pohon otomatis dibatasi hingga 200 simpul)")
        print(solver.format_ascii_tree(max_nodes=200))


def export_result(result: LMISResult, output_path: Path) -> None:
    suffix = output_path.suffix.lower()
    if suffix == ".json":
        payload = {
            "sequence": result.sequence,
            "mode": "strict" if result.strict else "non-decreasing",
            "max_length": result.max_length,
            "total_optimal_count": result.total_optimal_count,
            "subsequences": result.subsequences,
            "subsequence_indices": result.subsequence_indices,
            "truncated": result.truncated,
            "dp_lengths": result.dp_lengths,
            "dag_stats": {"vertices": result.node_count, "edges": result.edge_count},
            "execution_time_ms": round(result.execution_time_ms, 6),
        }
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    else:
        lines = [
            "Hasil Analisis LMIS (Largest Monotonically Increasing Subsequence)",
            f"Barisan       : {result.sequence}",
            f"Mode          : {'strict (<)' if result.strict else 'non-decreasing (<=)'}",
            f"Panjang Maks  : {result.max_length}",
            f"Total Solusi  : {result.total_optimal_count}",
            f"Ukuran DAG    : |V|={result.node_count}, |E|={result.edge_count}",
            f"Waktu (ms)    : {result.execution_time_ms:.4f}",
            "",
            "Daftar Subsequence Optimal:",
        ]
        for idx, (seq, pos) in enumerate(zip(result.subsequences, result.subsequence_indices), start=1):
            lines.append(f"  {idx}. {seq} (indeks: {pos})")
        output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n[OK] Hasil berhasil diekspor ke: {output_path.resolve()}")


def run_interactive() -> None:
    print_banner()
    strict = True
    last_result: Optional[LMISResult] = None
    last_solver: Optional[LMISGraphSolver] = None

    while True:
        mode_str = "Strict (<)" if strict else "Non-Decreasing (<=)"
        print(f"\n[Mode aktif: {mode_str}]")
        print("Pilih menu:")
        print("  1. Input barisan angka secara manual")
        print("  2. Gunakan contoh preset (termasuk contoh hal. 3)")
        print("  3. Generate barisan acak")
        print("  4. Muat barisan dari file (.txt / .csv)")
        print("  5. Ganti mode relasi (Strict '<' <-> Non-Decreasing '<=')")
        print("  6. Ekspor hasil terakhir ke file (.json / .txt)")
        print("  0. Keluar")

        choice = input("\nPilihan Anda [0-6]: ").strip()

        if choice == "0":
            print("Terima kasih telah menggunakan LMIS Solver Kelompok 4!")
            break
        elif choice == "5":
            strict = not strict
            print(f"[INFO] Mode relasi diubah menjadi: {'Strict (<)' if strict else 'Non-Decreasing (<=)'}")
            continue
        elif choice == "6":
            if last_result is None:
                print("[PERINGATAN] Belum ada hasil untuk diekspor. Jalankan analisis terlebih dahulu.")
                continue
            out = input("Masukkan nama file tujuan (mis. hasil.json atau hasil.txt): ").strip()
            if out:
                export_result(last_result, Path(out))
            continue

        sequence: Optional[List[Number]] = None
        if choice == "1":
            raw = input("Masukkan angka dipisah spasi/koma (mis. 4, 1, 13, 7, 0, 2, 8, 11, 3): ")
            try:
                sequence = parse_sequence(raw)
            except ValueError as err:
                print(f"[ERROR] {err}")
                continue
        elif choice == "2":
            print("\nDaftar Preset:")
            for key, (label, data) in PRESETS.items():
                print(f"  {key}. {label}: {data}")
            p = input("Pilih preset [1-5]: ").strip()
            if p not in PRESETS:
                print("[ERROR] Preset tidak ditemukan.")
                continue
            sequence = list(PRESETS[p][1])
        elif choice == "3":
            try:
                length = int(input("Jumlah elemen (mis. 10): ").strip())
                low = int(input("Nilai minimum (mis. 0): ").strip())
                high = int(input("Nilai maksimum (mis. 30): ").strip())
                if length < 0 or low > high:
                    raise ValueError("Panjang harus >= 0 dan nilai minimum <= maksimum.")
                sequence = [random.randint(low, high) for _ in range(length)]
            except ValueError as err:
                print(f"[ERROR] Input tidak valid: {err}")
                continue
        elif choice == "4":
            fpath = input("Masukkan path file (.txt/.csv): ").strip().strip('"')
            path = Path(fpath)
            if not path.is_file():
                print(f"[ERROR] File tidak ditemukan: {path}")
                continue
            try:
                sequence = parse_sequence(path.read_text(encoding="utf-8"))
            except ValueError as err:
                print(f"[ERROR] {err}")
                continue
        else:
            print("[ERROR] Pilihan tidak valid.")
            continue

        show_dag = input("Tampilkan representasi DAG? (y/N): ").strip().lower() == "y"
        show_tree = input("Tampilkan Pohon LMIS (ASCII)? (y/N): ").strip().lower() == "y"
        benchmark = input("Jalankan benchmark O(n^2) vs O(n log n)? (Y/n): ").strip().lower() != "n"

        last_solver = LMISGraphSolver(sequence, strict=strict)
        last_result = last_solver.solve_dag()
        print_result(last_result, last_solver, show_dag=show_dag, show_tree=show_tree, benchmark=benchmark)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="LMIS Solver berbasis Teori Graf (DAG & Pohon LMIS) — Kelompok 4"
    )
    parser.add_argument("-i", "--input", type=str, help="Barisan angka, mis. '4, 1, 13, 7, 0, 2, 8, 11, 3'")
    parser.add_argument("-f", "--file", type=str, help="Path file .txt/.csv berisi barisan angka")
    parser.add_argument(
        "-r", "--random", type=int, metavar="N", help="Generate N angka acak antara 0..100"
    )
    parser.add_argument(
        "-m",
        "--mode",
        choices=["strict", "non-decreasing"],
        default="strict",
        help="Mode relasi monotonik (default: strict)",
    )
    parser.add_argument("--show-dag", action="store_true", help="Tampilkan adjacency list DAG")
    parser.add_argument("--show-tree", action="store_true", help="Tampilkan visualisasi ASCII Pohon LMIS")
    parser.add_argument("--benchmark", action="store_true", help="Bandingkan waktu DAG O(n^2) vs Patience Sorting O(n log n)")
    parser.add_argument("--max-paths", type=int, default=100, help="Batas maksimum solusi LMIS yang ditampilkan")
    parser.add_argument("-e", "--export", type=str, help="Ekspor hasil ke file (.json atau .txt)")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.input and not args.file and args.random is None:
        run_interactive()
        return 0

    strict = args.mode == "strict"
    try:
        if args.input:
            sequence = parse_sequence(args.input)
        elif args.file:
            sequence = parse_sequence(Path(args.file).read_text(encoding="utf-8"))
        else:
            sequence = [random.randint(0, 100) for _ in range(max(0, args.random))]
    except Exception as err:
        print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    print_banner()
    solver = LMISGraphSolver(sequence, strict=strict)
    result = solver.solve_dag(max_paths=args.max_paths)
    print_result(
        result,
        solver,
        show_dag=args.show_dag,
        show_tree=args.show_tree,
        benchmark=args.benchmark,
    )

    if args.export:
        export_result(result, Path(args.export))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Tugas Praktikum 1 — Teori Graf: Largest Monotonically Increasing Subsequence (LMIS)

Implementasi program untuk menyelesaikan permasalahan **Largest Monotonically Increasing Subsequence (LMIS)** menggunakan pendekatan **Teori Graf** (*Directed Acyclic Graph* dan *Pohon LMIS*) beserta antarmuka **Web Visualizer Interaktif** dan **Python CLI**.

## Identitas Kelompok 4

| Nama | NRP |
| --- | --- |
| Dheva Alvian Alfarizzy E | 5053251005 |
| Mhd Ravy | 5053251018 |
| Ahmad Zaidaan | 5053251021 |

---

## Pemodelan Teori Graf

Diberikan barisan bilangan $A = (a_0, a_1, \dots, a_{n-1})$:

1. **Directed Acyclic Graph (DAG)** $G = (V, E)$:
   - Himpunan simpul $V = \{0, 1, \dots, n-1\}$ merepresentasikan posisi elemen pada barisan.
   - Sisi berarah $(i \to j) \in E$ ada jika dan hanya jika $i < j$ dan $a_i < a_j$ (mode *strictly increasing*) atau $a_i \le a_j$ (mode *non-decreasing*).
   - Karena setiap sisi selalu mengarah dari indeks kecil ke indeks besar ($i < j$), graf $G$ dijamin **asiklik (DAG)** dan urutan $0, 1, \dots, n-1$ merupakan *topological ordering* yang valid.
   - Permasalahan **LMIS** ekuivalen dengan mencari **Lintasan Terpanjang (*Longest Path*)** pada DAG $G$:
     $$\text{dp}[j] = 1 + \max_{(i \to j) \in E} \text{dp}[i]$$
   - Seluruh solusi optimal direkonstruksi dengan menelusuri *parent pointers* dari semua simpul dengan nilai $\text{dp}[j]$ maksimum.

2. **Pohon LMIS (*LMIS Tree*)**:
   - Berakar pada simpul virtual `ROOT` dengan cabang ke setiap elemen yang memenuhi relasi menaik.
   - Setiap lintasan dari `ROOT` menuju daun terdalam merupakan satu solusi LMIS.

3. **Patience Sorting + Binary Search ($O(n \log n)$)**:
   - Disertakan sebagai pembanding kinerja (*benchmark*) dan verifikasi silang terhadap pendekatan DAG Longest Path ($O(n^2)$).

---

## Fitur Utama

### 1. Web Visualizer Interaktif (`web/index.html`)
- **Tanpa instalasi / zero-dependency** — cukup buka `web/index.html` langsung di browser.
- **Visualisasi SVG Interaktif**: toggle antara tampilan **Graf DAG** dan **Pohon LMIS**.
- **Simulasi Step-by-Step DP**: tombol *Play / Pause / Prev / Next* untuk memperagakan pengisian tabel `dp[i]` saat presentasi.
- **Sorot Multi-Solusi**: klik salah satu dari semua solusi LMIS optimal untuk menyorot lintasannya secara langsung.
- **Input Fleksibel**: input manual (bilangan bulat, negatif, desimal), preset cepat (termasuk contoh klasik hal. 3), generator barisan acak, serta impor file `.txt` / `.csv`.
- **Mode Relasi**: mendukung *Strictly Increasing* (`<`) maupun *Non-Decreasing* (`<=`).
- **Ekspor**: salin hasil ke clipboard, unduh hasil `.json`, dan unduh diagram `.svg`.

### 2. Python CLI & Library (`python/`)
- **Mode Interaktif** (menu lengkap) maupun **Mode Argumen CLI** (untuk otomasi & demo cepat).
- Visualisasi **Adjacency List DAG** dan **Pohon LMIS berbasis ASCII** langsung di terminal.
- Benchmark otomatis $O(n^2)$ vs $O(n \log n)$ dan ekspor hasil ke `.json` / `.txt`.
- Dilengkapi **Unit Test Suite** (`python/test_lmis.py`) termasuk uji silang acak (*randomized cross-validation*).

---

## Struktur Direktori

```text
Tugas-Praktikum-Teori-Graf/
├── README.md
├── .gitignore
├── examples/
│   ├── classic_teori_graf.txt   # Contoh klasik hal. 3: 4, 1, 13, 7, 0, 2, 8, 11, 3
│   └── sample_data.csv          # Contoh input CSV
├── python/
│   ├── lmis_solver.py           # Implementasi inti DAG, Pohon LMIS, & Patience Sorting
│   ├── cli.py                   # Antarmuka CLI interaktif & berbasis argumen
│   └── test_lmis.py             # Automated unit tests
└── web/
    ├── index.html               # Halaman utama Web Visualizer
    ├── styles.css               # Styling responsif
    └── app.js                   # Solver JS, renderer SVG DAG/Tree, & simulasi step-by-step
```

---

## Cara Menjalankan

### A. Web Visualizer
Buka file `web/index.html` menggunakan browser modern (Chrome, Edge, Firefox, atau Safari).

### B. Python CLI (membutuhkan Python 3.9+)

**Mode interaktif:**
```bash
python python/cli.py
```

**Mode argumen langsung (contoh klasik hal. 3):**
```bash
python python/cli.py --input "4, 1, 13, 7, 0, 2, 8, 11, 3" --show-dag --show-tree --benchmark
```

**Membaca dari file dan mengekspor hasil ke JSON:**
```bash
python python/cli.py --file examples/classic_teori_graf.txt --mode strict --export hasil.json
```

**Menjalankan seluruh unit test:**
```bash
python -m unittest discover -s python -v
```

---

## Contoh Output (Kasus Klasik Hal. 3)

Input: `[4, 1, 13, 7, 0, 2, 8, 11, 3]` (Mode: *Strictly Increasing*)

- **Ukuran DAG:** $|V| = 9$ simpul, $|E| = 20$ sisi berarah
- **Panjang LMIS Maksimum:** `4`
- **Jumlah Solusi Optimal:** `4`
  1. `[4, 7, 8, 11]` (indeks: `[0, 3, 6, 7]`)
  2. `[1, 7, 8, 11]` (indeks: `[1, 3, 6, 7]`)
  3. `[1, 2, 8, 11]` (indeks: `[1, 5, 6, 7]`)
  4. `[0, 2, 8, 11]` (indeks: `[4, 5, 6, 7]`)

---

## Analisis Kompleksitas

| Pendekatan | Kompleksitas Waktu | Kompleksitas Ruang | Kelebihan |
| --- | --- | --- | --- |
| **DAG Longest Path (DP)** | $O(n^2)$ | $O(n^2)$ (menyimpan sisi DAG) | Dapat memodelkan seluruh relasi graf & menemukan **semua** solusi optimal |
| **Pohon LMIS (Tree)** | $O(2^n)$ kasus terburuk | $O(2^n)$ kasus terburuk | Sangat intuitif untuk visualisasi cabang pada input kecil ($n \le 12$) |
| **Patience Sorting + Binary Search** | $O(n \log n)$ | $O(n)$ | Sangat cepat untuk barisan berukuran besar ($n \ge 10^4$) |

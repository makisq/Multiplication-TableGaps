# Iterated Absolute Differences of Multiplication-Table Gaps

This repository contains the ancillary code and supplementary materials for the paper **"Iterated Absolute Differences of Multiplication-Table Gaps"** by Andrei R. Shishkovskii.

## Abstract

Sort the distinct products in the \(N \times N\) multiplication table, form their successive gaps, replace each constant run by a single gap, and split the resulting list into its odd and even positions. It is conjectured that iterating adjacent absolute differences on each list gives a final value in \(\{0, 1\}\) for every \(N > 10\). We prove that both lists require at least \(\frac{1}{2}\sqrt{N} - O(1)\) iterations before an entire row can be binary. A four-step inequality confines heights greater than \(2\lfloor 2\sqrt{N} \rfloor\) to one spatial residue class in one of the two lists at every fourth step. Using two overlapping product layers and a binary Pascal transform, we prove that columns near the large-product end contain at least a constant times \(N^{1/12}\) odd entries at depths beyond the separated layers, separated by at least a constant times \(N^{1/6}\) steps. We give a numerical criterion under which these odd entries force a prescribed global height bound. An exact computation verifies both final values for \(11 \le N \le 14300\). The conjecture remains open.


## Repository Contents

* `verify.cpp` — C++20 program for the exact computation.
* `plot_figures.py` — Python script to regenerate the figures from the paper.
* `multiplication-table-gaps.pdf` — The preprint of the article.

## Requirements

* Python 3, NumPy, Pillow, and ReportLab.
* **C++ compiler** (supporting C++20) to compile `verify.cpp`.

## How to Run

### 1. Regenerating Figures
To regenerate the figures from the paper, run:
```bash
python plot_figures.py
```
## 2 Exact Computation (C++)
The C++ program verify.cpp implements the exact computation and can be run on any subinterval of the tested range.
```
g++ -std=c++20 -O3 verify.cpp -o verify
```
To run the program (e.g., for the full tested range 11≤N≤1430011≤N≤14300):
bash
```
./verify 11 14300
```
The program prints both final values and binary times, and it reports a counterexample if it finds an apex greater than one.

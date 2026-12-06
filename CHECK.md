# CHECK — radar-20261205 build summary (5 Des 2026, ~22:40 WIB)

Kompetisi: `u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`
($500; juara 1 $151, 15 tempat). Tenggat: 7 Des 2026 03:00 WIB (2026-12-06T20:00Z).
Entry fee: TIDAK ADA (tidak ada field fee di competition.yaml) → GRATIS.

## File entry (~/workspace/makefun-micro/radar-20261205/)

- `main.py` (6.618 byte, Python 3.13 stdlib-only, ditulis dari nol via muse.write)
- `ANALYSIS.md` — analisa kompetitor + pendekatan + validasi LOSO
- `README.md` — 3 live badge make.fun (competition + rank + reward)
- `LICENSE` — MIT, baris pertama `SPDX-License-Identifier: MIT`
- `.makefun/owner.json` — wallet `9RczDY3e7sV6YEusSVXdZwgVMAfCP1wSFXiP9ZXqVegv`
- `CHECK.md` — file ini

Kit: `~/workspace/makefun-micro/kits/radar-20261205/` (kit.zip + extract).

## Pendekatan (ringkas)

Projector generatif + gate jenis minggu + daftar adaptif (bukan tiruan
logistic/GBM kompetitor): winsorize spike 2× median → slope Theil-Sen
log-daily di-shrink by reliability, dicap 0,10 untuk launch ≤4 hari →
proyeksi 30 hari (level median 5 hari terakhir × pertumbuhan selama
D = 12 + 12·staying-power hari, tail 0,95) → skor log(proyeksi/need) →
drift platform (median rasio last7/first7 game mapan) menentukan panjang
daftar: none → [], quiet → 2, normal → 6, viral → 10.

## Verifikasi lokal (official kit checker)

`node examples/reference/checker/pack/main.ts <input> <reference> <answer>`,
13/13 PASS — **100/100 poin dev**:

| ex1 1,000 | p01 0,613 | p02 0,613 | p03 0,765 | p04 0,624 | p05 0,494 |
| p06 0,653 | p07 0,498 | p08 0,860 | p09 0,779 | p10 1,000 | p11 1,000 | p12 1,000 |

- Deterministik: dua run penuh byte-identik (diff -r kosong).
- Kecepatan: ~0,05 dtk/case (cap 2 dtk); 13 case total ~0,6 dtk.
- Mode grader terverifikasi: scan /input → tulis /output tanpa argv
  (env MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR).
- LOSO penuh atas pipeline: 96/96, mean skor 0,688, 12/12 lolos.
- Estimasi hidden (bar 0,2/0,4/0,6 merata): ≈93/100.
- grade-local (docker) TIDAK dijalankan — verifikasi memakai checker resmi
  kit yang sama dengan yang dipakai grader.

## Judul submit yang diusulkan

**"Drift-Gated Generative Forecaster"**

## Yang BELUM dilakukan (kerja koordinator + parent)

- Upload GitHub ke repo `makefun-radar-20261205` (+ About: website bounty + topic `makefun`)
- Bundle / freshness / submit — JANGAN dilakukan builder.
- Catatan: repo About harus dipasang setelah file ter-push (repo kosong
  tidak bisa set About via web UI).

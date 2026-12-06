# CHECK — Radar entry, ditulis ulang + diperbaiki (6 Des 2026, ~21:00 WIB)

Kompetisi: `u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4`
($500; juara 1 $151, 15 tempat). Tenggat: 7 Des 2026 03:00 WIB
(2026-12-06T20:00Z). Entry fee: TIDAK ADA — tidak ada field fee di
`competition.yaml`, jadi entry ini GRATIS.

Sesi ini adalah builder terekam (recording 01a24ba4-fd98-73ea-93d8-b4c5707c74bb):
tiga dokumen ditulis ulang dari nol dengan kata-kata sendiri, dan `main.py`
mendapat dua perbaikan defensif lewat dua edit terpisah. Tidak ada file lain
yang disentuh — `.makefun/`, `LICENSE`, `muse-usage.jsonl`, dan
`transcripts.tar.gz` dibiarkan apa adanya.

## File entry (`~/workspace/makefun-micro/radar-20261205/`)

- `main.py` — 7.336 byte, 199 baris, Python 3.13 stdlib-only
- `ANALYSIS.md` — 7.750 byte, 145 baris; analisa kompetitor + desain +
  validasi LOSO, ditulis ulang segar
- `README.md` — 3.736 byte, 70 baris; 3 live badge make.fun (competition +
  rank + reward) + tautan bounty, ditulis ulang segar
- `CHECK.md` — file ini
- `LICENSE` — MIT, baris pertama `SPDX-License-Identifier: MIT`
- `.makefun/owner.json` — wallet `9RczDY3e7sV6YEusSVXdZwgVMAfCP1wSFXiP9ZXqVegv`

Kit: `~/workspace/makefun-micro/kits/radar-20261205/` (kit.zip + extract).

## Dua perbaikan pada main.py (sesi ini)

1. **`game_score`: hardening input `daily_visits`.** Dulu `list(game["daily_visits"])`
   langsung — baris tanpa field itu, atau berisi nilai non-numerik, melempar
   dan membuang satu game (atau, tanpa try di pemanggil, snapshot). Sekarang
   diambil lewat `.get()`, disaring ke angka ≥ 0 saja, dipotong ke 14 hari,
   dan game tanpa hari valid mengembalikan skor terendah (-30,0).
2. **`rank_snapshot`: guard snapshot malformed.** Dulu `snapshot["games"]`
   langsung — snapshot tanpa key `games`, atau `games` bukan list, melempar
   KeyError. Sekarang dicek `isinstance(snapshot, dict)` + `isinstance(games,
   list)`; snapshot malformed mengembalikan daftar kosong dengan bersih.

Keduanya tidak mengubah perilaku pada data valid — dibuktikan di bawah.

## Desain (ringkas)

Projector generatif + gate jenis minggu + daftar adaptif, bukan tiruan
logistic/GBM kompetitor: winsorize spike 2× median → slope Theil-Sen
log-daily di-shrink by reliability, dicap 0,10 untuk launch ≤4 hari →
proyeksi 30 hari (level median 5 hari terakhir × pertumbuhan selama
D = 12 + 12·staying-power hari, tail 0,95) → skor log(proyeksi/need) →
drift platform (median rasio last7/first7 game mapan) menentukan panjang
daftar: none → [], quiet → 2, normal → 6, viral → 10. Detail penuh di
`ANALYSIS.md`.

## Verifikasi setelah edit (6 Des ~21:00 WIB)

**A. Kit checker resmi** — `node cli/makefun.mjs check --kit . --repo
~/workspace/makefun-micro/radar-20261205`, dari dir kit:
**6 passed, 0 failed, 17 skipped, 3 checked at submission.**
Yang skip adalah gate transkrip (dijalankan server saat submit, bukan
di sini) dan cek-cek at-submission (`repo_owner`, `source_bundle`,
`duplicate_snapshot`). Catatan checker: "ok: every check run here passes".
Kit lokal level 127 vs situs level 139 — hanya pemberitahuan, bukan
kegagalan.

**B. Output byte-identik dengan versi sebelum edit.** `main.py` pra-edit
diambil dari HEAD git (746a4b4), keduanya dijalankan pada 13 input practice;
`diff -r` atas 13 output: **identik byte-per-byte, 13/13 case.**

**C. Reference checker resmi kit** — `node examples/reference/checker/pack/main.ts`
per case atas output baru: **13/13 PASS, 100/100 poin dev.**

| ex1 1,000 | p01 0,613 | p02 0,613 | p03 0,765 | p04 0,624 | p05 0,494 |
| p06 0,653 | p07 0,498 | p08 0,860 | p09 0,779 | p10 1,000 | p11 1,000 | p12 1,000 |

- Deterministik: dua run penuh byte-identik (diff -r kosong).
- Kecepatan: ~0,05 dtk/case (cap 2 dtk); 13 case total ~0,6 dtk.
- Mode grader terverifikasi sebelumnya: scan /input → tulis /output tanpa
  argv (env MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR).
- LOSO penuh atas pipeline: 96/96, mean skor 0,688, 12/12 lolos.
- Estimasi hidden (bar 0,2/0,4/0,6 merata): ≈93/100.
- grade-local (docker) TIDAK dijalankan — verifikasi memakai checker resmi
  kit yang sama dengan yang dipakai grader.

## Judul submit

**"Drift-Gated Generative Forecaster"**

## Yang BELUM dilakukan (kerja koordinator + parent)

- Upload GitHub ke repo `makefun-radar-20261205` (+ About: website bounty +
  topic `makefun`)
- Bundle / freshness / submit — JANGAN dilakukan builder.
- Catatan: repo About harus dipasang setelah file ter-push (repo kosong
  tidak bisa set About via web UI).
- Commit lokal TIDAK dibuat di sesi ini — working tree dibiarkan dengan
  file baru untuk di-upload parent.

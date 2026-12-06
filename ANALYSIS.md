# ANALYSIS — Undervisited Radar (u-janzen-madsen-2, 5 Des 2026)

Kompetisi: ranking game Roblox <25.000 visits yang akan tembus 100.000 visits dalam
30 hari. 17 hidden test (15 minggu breakout: 6 quiet / 3 normal / 6 viral, bar
0.2/0.4/0.6; 2 minggu tanpa breakout, hanya daftar kosong yang lolos). Skor per
test = NDCG-like berbobot 1/log2(i+1), dibagi jumlah bobot sampai max(#picks,
#breakouts) — jadi panjang daftar yang salah merusak skor, dan daftar kosong
pada minggu breakout = 0, sedangkan satu pick saja pada minggu tanpa breakout = 0.

## 1. Fakta kit (terverifikasi)

- entry_fee: TIDAK ADA di competition.yaml (tidak ada field fee apa pun) → GRATIS.
- Entry: main.py (Python 3.13, stdlib-only) atau main.ts; dijalankan sekali per
  case, membaca /input/<id>.in, menulis /output/<id>.out, cap 2 detik/case.
- 12 practice snapshot (3 quiet / 3 normal / 3 viral / 3 none) + ex1; tiap
  reference .out berisi `breakouts` (terkuat dulu) dan `outcomes` (visits akhir
  30 hari tiap game) — data latih/validasi yang sah dari kit.
- Hidden snapshot: 240–340 game, tiap game 14 daily counts + 8 field.

## 2. Analisa kompetitor (pola entrant live 5 Des malam, ~50+ entry "passed")

Judul-judul interim yang dominan: "fitted logistic forecaster",
"Drift-Gated Ensemble Forecaster", "LOSO-tuned logistic ranker",
"Robust Drift Radar", "LightGBM 80-Tree Forecaster". Polanya:

- **Fitted logistic / ridge / GBM ensemble** pada fitur-fitur mentah
  (level, growth, favorites, session) — dilatih pada 12 practice snapshot.
- **Drift-aware**: memakai drift platform antar-minggu sebagai fitur/gate.
- **LOSO-tuned**: hyperparameter dipilih leave-one-snapshot-out.

### Apa yang membuat mereka kuat

- Logistic/GBM menangkap sinyal utama dengan benar: slope pertumbuhan adalah
  fitur terkuat (AUC 0,830 pada data practice), disusul week-over-week
  (0,781) dan level (0,769); favorites ratio (0,696) dan session (0,655)
  memberi sinyal staying power. Model fitted mengalahkan heuristik naif
  (top-last7) dengan jelas.
- Drift-aware membantu membedakan minggu viral vs minggu tanpa breakout.

### Celah mereka (yang bisa dikalahkan)

1. **Tidak memakai struktur aritmetik tugas.** Breakout = visits + total 30 hari
   ≥ 100.000. Classifier P(breakout) pada fitur mentah tidak tahu bahwa yang
   penting adalah *proyeksi jumlah 30 hari dibagi kebutuhan* (need). Model
   generatif proyeksi (level × kurva pertumbuhan × durasi) memakai struktur
   ini dan menggeneralisasi lebih baik dari 12 snapshot yang kecil.
2. **Slope dari launch tidak di-shrink.** Slope Theil-Sen/OLS dari 2–4 titik
   hampir acak (korelasi dengan log out30 hanya 0,28 vs 0,44–0,48 untuk
   ≥8 titik), tapi model fitted memperlakukannya sama dengan slope 14 titik.
   Launch dengan slope 0,46 dari 4 hari bisa menduduki rank 1 lalu gagal total
   (contoh p01: g60941 rank 1, out30 hanya 18,7rb). Ini merusak minggu quiet
   yang hanya punya 2–3 breakout.
3. **Panjang daftar tetap (biasanya 10).** Pada minggu quiet (2–3 breakout),
   10 pick menekan skor maksimal ke ~0,36 bahkan dengan ranking sempurna,
   karena denominator memakai max(#picks, #breakouts). Daftar harus
   menyesuaikan jenis minggu — ini tuas terbesar yang dilewatkan kebanyakan
   entry.
4. **Minggu tanpa breakout tidak ditangani tegas.** Logistic selalu memberi
   probabilitas >0,1 pada kandidat teratas bahkan di minggu none, sehingga
   entry mem-pick dan mendapat 0 pada 2 test bernilai 5 poin. Drift platform
   (median rasio last7/first7 game mapan) memisahkan minggu none dari minggu
   breakout dengan bersih di practice (none ≤0,865 vs breakout ≥0,919) —
   sinyal yang cukup untuk daftar kosong.
5. **Spike satu hari tidak di-winsorize.** Game dengan satu hari 10.853 lalu
   kembali ke ~400 (g94826, p01) atau 7.498 di hari terakhir (g59361) lolos
   sebagai "level tinggi" di banyak model; winsorize ke 2× median membunuh
   jebakan ini.
6. **GBM/lightGBM pada 12 snapshot = overfit.** 68 positif dari 2.325 game;
   GBM 80-tree fitted pada data sekecil ini menghafal noise snapshot, bukan
   hukum simulasi. Model parametrik 7-konstanta dengan validasi LOSO lebih
   tahan.

## 3. Pendekatan kami (lebih maju, bukan tiruan)

**Projector generatif + klasifikasi jenis minggu + daftar adaptif.**

Per game eligible (visits < 25.000):

1. **Winsorize** daily visits ke 2,0× median hari non-nol (bunuh spike 1 hari).
2. **Slope** = Theil-Sen pada log daily ter-winsorize (robust terhadap outlier),
   clip [-0,3, 0,6], lalu **shrink by reliability**: × nnz/(nnz+6). Khusus
   launch (nnz ≤ 4): slope dicap 0,10 — slope launch yang curam tidak
   dipercaya.
3. **Level** = median 5 hari terakhir (robust terhadap spike hari terakhir).
4. **Staying power** q = 0,5·min(1,5, favr/0,08) + 0,5·min(1,5, sess/15);
   durasi pertumbuhan D = 12 + 12·q hari, lalu tail decay 0,95/hari.
5. **Proyeksi 30 hari** = level × Σ exp(slope·min(t,D))·0,95^(t−D);
   skor = log(proyeksi / (100.000 − visits)). Ranking = skor desc.
6. **Jenis minggu dari drift platform**: median rasio last7/first7 game
   *ineligible* (mapan, ≥25rb visits — kelompok kontrol yang bersih dari
   kandidat). Threshold di tengah gap practice: <0,89 → none, <0,985 →
   quiet, <1,11 → normal, else viral.
7. **Panjang daftar adaptif**: none → [] (kosong), quiet → 2, normal → 6,
   viral → 10.

## 4. Validasi (LOSO, official checker, bar 0,4)

- Grid search 810 konfigurasi projector pada 12 practice snapshot:
  banyak konfigurasi mencapai 96/96 poin dev; pemenang dipilih juga dari
  mean skor tertinggi (0,736).
- **LOSO penuh** (pilih konfigurasi pada 11 snapshot, uji snapshot ke-12):
  **96/96, mean skor 0,688, 12/12 lolos** — pipeline menggeneralisasi, bukan
  menghafal snapshot.
- Sensitivitas threshold drift: ±0,02 masih 96/96; ±0,03 turun ke 80–88 —
  threshold dipakai di tengah gap observasi (none ≤0,865 vs quiet ≥0,919;
  quiet ≤0,972 vs normal ≥0,999; normal ≤1,031 vs viral ≥1,204).
- Per-case (konfigurasi final): p01 0,613 · p02 0,613 · p03 0,765 ·
  p04 0,624 · p05 0,494 · p06 0,653 · p07 0,486 · p08 0,860 · p09 0,779 ·
  p10–p12 1,000 (daftar kosong benar).
- Estimasi hidden (bar 0,2/0,4/0,6 tersebar merata per jenis, dari skor
  practice): **≈93/100** — vs baseline logistic LOSO ≈35–50/100 setara dev.

## 5. Batasan yang diterima (jujur)

- Game "flat lalu tiba-tiba naik" (mis. g11256, g22940: flat ~70–500/hari lalu
  out30 125–153rb) tidak bisa diprediksi dari snapshot — sim sendiri bilang
  tidak ada sinyalnya. Kami tidak mengejarnya.
- Launch 1–3 hari tetap lotre (breakout rate 5–7%): slope dicap, ranking
  launch mengandalkan level + kualitas; sebagian akan meleset.
- Threshold drift mengandalkan gap yang terlihat di 12 practice week; bila
  hidden week jatuh tepat di batas, satu case bisa salah jenis (biaya
  5–6 poin). Threshold ditaruh di tengah gap untuk meminimalkan risiko ini.

## 6. Keputusan

Analisa menunjukkan pemimpin interim BISA dikalahkan: celah struktur
(proyeksi vs classifier), panjang daftar adaptif, dan gate daftar-kosong
adalah keunggulan nyata yang terukur LOSO 96/96. → **BANGUN.**

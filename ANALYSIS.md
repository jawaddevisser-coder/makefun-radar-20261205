# Analisa — Undervisited Radar (u-janzen-madsen-2, 5 Des 2026)

Tugas: dari satu snapshot game Roblox, susun daftar game di bawah 25.000
visits yang paling mungkin menembus 100.000 visits dalam 30 hari ke depan.

## Ringkasnya: kenapa entry ini dibangun

Skor tiap hidden test memakai pembobotan mirip NDCG — bobot `1/log2(i+1)`
per posisi — lalu dibagi jumlah bobot sampai `max(#picks, #breakouts)`.
Dua konsekuensi yang menentukan seluruh desain:

- Panjang daftar yang salah menghukum skor, bahkan bila urutannya sempurna.
  Minggu quiet hanya punya 2–3 breakout; daftar 10 pick menekan skor
  maksimum ke sekitar 0,36.
- Pada minggu tanpa breakout, daftar kosong adalah satu-satunya jawaban
  yang lolos — satu pick saja bernilai 0.

Hidden test terdiri dari 17 minggu: 15 minggu breakout (6 quiet, 3 normal,
6 viral; bar 0,2 / 0,4 / 0,6) dan 2 minggu tanpa breakout. Jadi separuh
pekerjaan adalah merangking dengan benar, separuh lagi adalah tahu kapan
harus diam dan kapan harus pendek.

## Apa yang diberikan kit

- `entry_fee` tidak ada di `competition.yaml` — tidak ada field fee apa pun,
  entry ini GRATIS.
- Entry berupa `main.py` (Python 3.13, stdlib saja) atau `main.ts`; dijalankan
  sekali per case, membaca `/input/<id>.in`, menulis `/output/<id>.out`,
  batas 2 detik per case.
- 12 practice snapshot (3 quiet / 3 normal / 3 viral / 3 none) plus contoh
  ex1. Tiap reference `.out` memuat `breakouts` (terkuat dulu) dan `outcomes`
  (visits akhir 30 hari tiap game) — data latih dan validasi yang sah.
- Snapshot hidden berisi 240–340 game; tiap game membawa 14 daily counts
  dan 8 field.

## Peta kompetitor (entrant live, 5 Des malam, 50+ entry "passed")

Judul-judul yang mendominasi papan interim: "fitted logistic forecaster",
"Drift-Gated Ensemble Forecaster", "LOSO-tuned logistic ranker",
"Robust Drift Radar", "LightGBM 80-Tree Forecaster". Tiga pola berulang:

- **Classifier fitted** (logistic / ridge / GBM ensemble) di atas fitur
  mentah: level, growth, favorites, session — dilatih pada 12 practice
  snapshot.
- **Sadar drift**: drift platform antar-minggu dipakai sebagai fitur atau
  gate.
- **LOSO-tuned**: hyperparameter dipilih dengan leave-one-snapshot-out.

### Yang mereka lakukan dengan benar

Sinyal utamanya memang sudah mereka tangkap. Pada data practice, slope
pertumbuhan adalah fitur terkuat (AUC 0,830), diikuti week-over-week
(0,781) dan level (0,769); favorites ratio (0,696) dan session (0,655)
menambah sinyal staying power. Model fitted jelas mengalahkan heuristik
naif seperti top-last-7, dan kesadaran drift membantu memisahkan minggu
viral dari minggu tanpa breakout.

### Enam celah yang mereka biarkan terbuka

1. **Struktur aritmetik tugas tidak dipakai.** Breakout berarti visits
   ditambah total 30 hari ≥ 100.000. Classifier `P(breakout)` atas fitur
   mentah tidak tahu bahwa yang penting adalah *proyeksi jumlah 30 hari
   dibagi kebutuhan* (need). Proyeksi generatif — level × kurva pertumbuhan
   × durasi — memakai struktur ini langsung dan menggeneralisasi lebih baik
   dari 12 snapshot yang kecil.
2. **Slope launch tidak di-shrink.** Slope Theil-Sen/OLS dari 2–4 titik
   hampir acak: korelasinya dengan log out30 hanya 0,28, melawan 0,44–0,48
   untuk ≥8 titik. Tapi model fitted memperlakukan slope 4 titik sama
   dengan slope 14 titik. Launch berslope 0,46 dari 4 hari bisa duduk di
   rank 1 lalu gagal total — contoh p01: g60941 rank 1, out30 cuma 18,7rb.
   Ini mematikan minggu quiet yang hanya punya 2–3 breakout.
3. **Panjang daftar tetap, biasanya 10.** Di minggu quiet, 10 pick menekan
   skor maksimum ke ~0,36 walau rankingnya sempurna, karena denominator
   memakai `max(#picks, #breakouts)`. Panjang daftar harus mengikuti jenis
   minggu — tuas terbesar yang dilewatkan kebanyakan entry.
4. **Minggu tanpa breakout tidak ditangani tegas.** Logistic selalu memberi
   probabilitas >0,1 pada kandidat teratas bahkan di minggu none, sehingga
   entry mem-pick dan mendapat 0 pada 2 test bernilai 5 poin. Drift
   platform — median rasio last7/first7 game mapan — memisahkan minggu none
   dari minggu breakout dengan bersih di practice (none ≤0,865 vs breakout
   ≥0,919). Sinyal itu cukup untuk daftar kosong.
5. **Spike satu hari tidak di-winsorize.** Game dengan satu hari 10.853
   lalu kembali ke ~400 (g94826, p01) atau 7.498 di hari terakhir (g59361)
   lolos sebagai "level tinggi" di banyak model. Winsorize ke 2× median
   membunuh jebakan ini.
6. **GBM/LightGBM di 12 snapshot = overfit.** Hanya 68 positif dari 2.325
   game; GBM 80-tree yang difit pada data sekecil ini menghafal noise
   snapshot, bukan hukum simulasi. Model parametrik 7-konstanta dengan
   validasi LOSO lebih tahan.

## Desain kami: projector generatif + klasifikasi minggu + daftar adaptif

Untuk tiap game eligible (visits < 25.000):

1. **Winsorize** daily visits ke 2,0× median hari non-nol — bunuh spike
   satu hari.
2. **Slope** = Theil-Sen pada log daily ter-winsorize (robust terhadap
   outlier), clip [-0,3, 0,6], lalu **shrink by reliability**: ×
   `nnz/(nnz+6)`. Khusus launch (nnz ≤ 4): slope dicap 0,10 — slope launch
   yang curam tidak dipercaya.
3. **Level** = median 5 hari terakhir (robust terhadap spike hari terakhir).
4. **Staying power** q = 0,5·min(1,5, favr/0,08) + 0,5·min(1,5, sess/15);
   durasi pertumbuhan D = 12 + 12·q hari, lalu tail decay 0,95/hari.
5. **Proyeksi 30 hari** = level × Σ exp(slope·min(t,D))·0,95^(t−D);
   skor = log(proyeksi / (100.000 − visits)). Ranking = skor desc.
6. **Jenis minggu dari drift platform**: median rasio last7/first7 game
   *ineligible* (mapan, ≥25rb visits — kelompok kontrol yang bersih dari
   kandidat). Threshold di tengah gap practice: <0,89 → none, <0,985 →
   quiet, <1,11 → normal, selebihnya viral.
7. **Panjang daftar adaptif**: none → [] (kosong), quiet → 2, normal → 6,
   viral → 10.

## Bukti: validasi LOSO dan checker resmi (bar 0,4)

- Grid search 810 konfigurasi projector pada 12 practice snapshot: banyak
  konfigurasi mencapai 96/96 poin dev; pemenang dipilih juga dari mean skor
  tertinggi (0,736).
- **LOSO penuh** — konfigurasi dipilih pada 11 snapshot, diuji pada snapshot
  ke-12: **96/96, mean skor 0,688, 12/12 lolos**. Pipeline menggeneralisasi,
  bukan menghafal snapshot.
- Sensitivitas threshold drift: ±0,02 masih 96/96; ±0,03 turun ke 80–88.
  Threshold ditaruh di tengah gap observasi (none ≤0,865 vs quiet ≥0,919;
  quiet ≤0,972 vs normal ≥0,999; normal ≤1,031 vs viral ≥1,204).
- Per-case (konfigurasi final): p01 0,613 · p02 0,613 · p03 0,765 ·
  p04 0,624 · p05 0,494 · p06 0,653 · p07 0,486 · p08 0,860 · p09 0,779 ·
  p10–p12 1,000 (daftar kosong benar).
- Estimasi hidden — bar 0,2/0,4/0,6 tersebar merata per jenis, dari skor
  practice: **≈93/100**, melawan baseline logistic LOSO ≈35–50/100 setara dev.

## Batasan yang kami terima, apa adanya

- Game "flat lalu tiba-tiba naik" (mis. g11256, g22940: flat ~70–500/hari
  lalu out30 125–153rb) tidak bisa diprediksi dari snapshot — sim sendiri
  bilang tidak ada sinyalnya. Kami tidak mengejarnya.
- Launch 1–3 hari tetap lotre (breakout rate 5–7%): slope dicap, ranking
  launch mengandalkan level + kualitas; sebagian akan meleset.
- Threshold drift mengandalkan gap yang terlihat di 12 practice week; bila
  hidden week jatuh tepat di batas, satu case bisa salah jenis (biaya
  5–6 poin). Threshold ditaruh di tengah gap untuk meminimalkan risiko ini.

## Keputusan

Analisa menunjukkan pemimpin interim BISA dikalahkan: celah struktur
(proyeksi vs classifier), panjang daftar adaptif, dan gate daftar-kosong
adalah keunggulan nyata yang terukur LOSO 96/96. → **BANGUN.**

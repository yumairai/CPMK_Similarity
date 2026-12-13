# Perbandingan CPMK / Sub-CPMK Antar Universitas

Proyek untuk menilai kemiripan semantik rumusan CPMK dan Sub-CPMK dua universitas
dengan model yang di-fine-tune. Tiap item diberi skor dan label SETARA, BERKAITAN,
atau BERBEDA, lalu item tanpa padanan ditandai sebagai gap.

## Struktur

```
app.py      dashboard Streamlit (CPMK Atlas)
cpmk/       backend: validasi data, model, analisis, Bloom, hierarki
data/       contoh CPMK dua universitas
notebook/   fine-tuning dan benchmark model (dijalankan di Google Colab)
```

## Dashboard

```bash
streamlit run app.py
```

Tab: Ringkasan (indeks kesetaraan + gauge), Hierarki (treemap CPMK→Sub dan skor gabungan),
Peta & Alur (Sankey dan peta semantik 2D), Bloom (profil kognitif dan peringatan beda level),
Detail (heatmap, padanan, 1-ke-1 Hungarian, pencarian bebas), Gap, Export Excel.

Level Bloom dideteksi dari kamus kata kerja operasional (`cpmk/bloom.py`), bukan model;
kata kerja di luar kamus ditandai tidak terdeteksi. Indeks kesetaraan = rata-rata dua arah
dari porsi SETARA (bobot 1) dan BERKAITAN (bobot 0,5).

## Model

Data latih 4.110 pasangan, validasi 749, uji 764. Hasil pada data uji setelah fine-tuning:

| Model | Arsitektur | Spearman | Hard-Neg AUC | MAE | Macro F1 |
|-------|------------|----------|--------------|-----|----------|
| multilingual-e5-base | Bi-Encoder | 0.9459 | 0.9992 | 0.1146 | 0.7956 |
| all-indo-e5-small-v4 | Bi-Encoder | 0.9334 | 0.9981 | 0.1608 | 0.6839 |
| indobert-base-p1 | Cross-Encoder | 0.9317 | 0.9997 | 0.0776 | 0.8084 |

Default `multilingual-e5-base` (Spearman tertinggi). Ketiga model bisa dipilih; Cross-Encoder
menilai tiap pasangan satu per satu sehingga lebih lambat.

## Instalasi

```bash
pip install -r requirements.txt
python -m cpmk.pipeline   # cek cepat tanpa download model, harus mencetak "ok"
```

## Cara pakai

```python
import pandas as pd

from cpmk.analysis import to_excel
from cpmk.config import DATA_DIR, DEFAULT_MODEL
from cpmk.data import clean_and_validate
from cpmk.model import load_model
from cpmk.pipeline import compare

df_a, errors_a, warnings_a = clean_and_validate(pd.read_csv(DATA_DIR / "univ_a.csv", dtype=str), "Univ A")
df_b, errors_b, warnings_b = clean_and_validate(pd.read_csv(DATA_DIR / "univ_b.csv", dtype=str), "Univ B")
# kalau errors_* tidak kosong, df-nya None: tampilkan error dan berhenti

model = load_model(DEFAULT_MODEL)  # diunduh sekali; di dashboard, cache hasilnya
hasil = compare(model, df_a, df_b)
excel = to_excel(hasil["pairs_a"], hasil["gap_a"], hasil["gap_b"], hasil["matrix"])
```

## Input

CSV atau Excel dengan kolom berikut (contoh di `data/`):

| kolom | isi |
|-------|-----|
| kode  | kode item, mis. `CPMK-1`, `SUB-1.1` |
| level | `CPMK` atau `SUB` |
| induk | kode CPMK induk, boleh kosong |
| teks  | rumusan CPMK / Sub-CPMK |

## Output `compare()`

| kunci | isi |
|-------|-----|
| `pairs_a`, `pairs_b` | padanan terbaik tiap item: Kode, Teks, Kode Terdekat, Teks Terdekat, Skor, Label, Saling Terbaik |
| `gap_a`, `gap_b` | item tanpa padanan (skor < ambang BERKAITAN) |
| `matrix` | skor semua pasangan A × B |
| `coverage_a`, `coverage_b` | porsi item yang punya padanan (0 sampai 1) |

Label: skor ≥ 0.65 SETARA, ≥ 0.45 BERKAITAN, selain itu BERBEDA.
Ambang bisa diubah lewat `compare(..., t_setara=..., t_berkaitan=...)`.

Fungsi bantu lain: `cpmk.data.read_upload`, `parse_pasted`, `template_csv`, dan `cpmk.analysis.top_k`.

Model default `odeee/cpmk-multilingual-e5-base`, bisa diganti lewat env var `MODEL_PATH`.

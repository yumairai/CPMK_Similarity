# Dashboard Perbandingan CPMK / Sub-CPMK

Aplikasi Streamlit untuk membandingkan rumusan CPMK dan Sub-CPMK dua universitas
memakai model embedding E5 (hasil fine-tuning `intfloat/multilingual-e5-base`).

## Cara menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Model

- Default: `intfloat/multilingual-e5-base` (diunduh otomatis dari Hugging Face).
- Untuk memakai model hasil fine-tuning, isi **Path / Hub ID model** di sidebar
  dengan folder hasil `model.save(...)` dari notebook, atau set env var:

```bash
MODEL_PATH=./model_cpmk_e5 streamlit run app.py
```

Teks di-encode dengan prefix `"query: "` dan `normalize_embeddings=True`,
sehingga skor kemiripan = cosine similarity (dot product).

## Label (bisa diubah lewat slider)

| Skor        | Label     |
|-------------|-----------|
| ≥ 0.65      | SETARA    |
| 0.45 – 0.65 | BERKAITAN |
| < 0.45      | BERBEDA   |

## Format data

CSV atau Excel dengan kolom:

| kolom | isi |
|-------|-----|
| kode  | kode item, mis. `CPMK-1`, `SUB-1.1` |
| level | `CPMK` atau `SUB` |
| induk | kode CPMK induk (untuk Sub-CPMK), boleh kosong |
| teks  | rumusan CPMK / Sub-CPMK |

Contoh ada di `data/univ_a.csv` dan `data/univ_b.csv`; template bisa diunduh dari sidebar.
Bisa juga menempel teks langsung (satu CPMK per baris).

## Isi dashboard

1. **Input Data** – upload / tempel / data contoh, validasi kolom, teks kosong, dan duplikat.
2. **Ringkasan** – KPI, cakupan dua arah, donut label, histogram skor.
3. **Kesamaan** – heatmap A × B, tabel padanan terbaik (dengan penanda saling terbaik), top-3 kandidat.
4. **Gap** – item tanpa padanan (skor maksimum < ambang BERKAITAN) di masing-masing universitas.
5. **Export** – file Excel dengan sheet Pasangan, Gap A, Gap B, Matriks.

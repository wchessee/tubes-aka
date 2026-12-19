# Fibonacci Retracement – Iteratif vs Rekursif (Streamlit)

## Menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Struktur
- `app.py` – antarmuka Streamlit (pengaturan, tabel, grafik, level Fibonacci)
- `algoritma.py` – algoritma iteratif & rekursif
- `data/` – dataset (NVDA, AAPL, AMZN, NFLX, TSLA; sumber: Yahoo Finance/Kaggle)

## Algoritma
| Tahap | Iteratif | Rekursif |
|---|---|---|
| F(n) | O(n) | O(2ⁿ) naif / O(n) memoization |
| Swing high/low | O(m) loop | O(m) divide & conquer |

"""Aplikasi Streamlit - Fibonacci Retracement: Iteratif vs Rekursif.
Jalankan:  streamlit run app.py
"""
import statistics
import time
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import algoritma as alg

DATA_DIR = Path(__file__).parent / "data"
DATASETS = ["NVDA", "AAPL", "AMZN", "NFLX", "TSLA"]
MAX_REKURSIF_NAIF = 40          # F(40) rekursif naif ~ 10+ detik
ALG_ITER, ALG_REK, ALG_MEMO = "Iteratif", "Rekursif", "Rekursif + memoization"

st.set_page_config(page_title="Fibonacci Retracement – Iteratif vs Rekursif",
                   page_icon="📈", layout="wide")


# ------------------------------------------------------------------ data
@st.cache_data
def load_csv(name):
    d = pd.read_csv(DATA_DIR / f"{name}.csv")
    d["Date"] = pd.to_datetime(d["Date"], errors="coerce")
    # buang baris kosong (mis. hari tanpa perdagangan) agar perbandingan High/Low valid
    return d.dropna(subset=["Date", "High", "Low", "Close"]).reset_index(drop=True)


def get_dataframe(source, upload):
    if source == "Upload CSV" and upload is not None:
        d = pd.read_csv(upload)
        need = {"Date", "High", "Low", "Close"}
        if not need.issubset(d.columns):
            st.error(f"CSV harus memiliki kolom: {', '.join(sorted(need))}")
            st.stop()
        d["Date"] = pd.to_datetime(d["Date"], errors="coerce")
        return d.dropna(subset=["Date", "High", "Low", "Close"]).reset_index(drop=True), "Upload"
    return load_csv(source if source in DATASETS else DATASETS[0]), source


# ---------------------------------------------------------------- timing
def bench(fn, repeats):
    """Median waktu (detik) per panggilan; fungsi yang sangat cepat
    dijalankan berulang dalam satu pengukuran agar akurat."""
    t0 = time.perf_counter()
    fn()
    first = time.perf_counter() - t0
    inner = 1 if first > 1e-3 else min(2000, max(1, int(2e-3 / max(first, 1e-8))))
    ts = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        for _ in range(inner):
            fn()
        ts.append((time.perf_counter() - t0) / inner)
    return statistics.median(ts)


def make_sizes(max_size, n_points):
    n_points = max(2, n_points)
    sizes = {1, max_size}
    for i in range(1, n_points):
        sizes.add(max(1, round(max_size * i / (n_points - 1))))
    return sorted(sizes)


def run_experiment(kind, algs, sizes, repeats, high=None, low=None, progress=None):
    rows = []
    for idx, s in enumerate(sizes):
        row = {"Input size": s}
        for a in algs:
            if kind == "fib":
                if a == ALG_ITER:
                    fn = lambda: alg.fib_iter(s)
                elif a == ALG_REK:
                    if s > MAX_REKURSIF_NAIF:
                        row[a] = None
                        continue
                    fn = lambda: alg.fib_rec(s)
                else:
                    fn = lambda: alg.fib_memo(s)
            else:
                hh, ll = high[:s], low[:s]
                fn = (lambda: alg.swing_iter(hh, ll)) if a == ALG_ITER else \
                     (lambda: alg.swing_rec(hh, ll, 0, s - 1))
            reps = repeats if not (kind == "fib" and a == ALG_REK and s > 30) else min(repeats, 3)
            if a == ALG_MEMO:
                row[a] = alg.run_big_stack(lambda: bench(fn, reps))
            else:
                row[a] = bench(fn, reps)
        rows.append(row)
        if progress:
            progress.progress((idx + 1) / len(sizes), text=f"Mengukur input size {s} …")
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- UI
st.title("📈 Fibonacci Retracement – Iteratif vs Rekursif")
st.caption("Tugas Besar Analisis Kompleksitas Algoritma · Studi kasus: Keuangan & Pasar Saham")

with st.sidebar:
    st.header("⚙️ Pengaturan")
    eksperimen = st.radio(
        "Eksperimen",
        ["Hitung deret Fibonacci F(n)", "Cari swing high/low (data saham)"],
        help="F(n) menurunkan rasio retracement. Swing high/low mencari harga "
             "tertinggi & terendah sebagai dasar level retracement.")
    kind = "fib" if eksperimen.startswith("Hitung") else "swing"

    opsi = [ALG_ITER, ALG_REK] + ([ALG_MEMO] if kind == "fib" else [])
    algs = st.multiselect("Algoritma", opsi, default=[ALG_ITER, ALG_REK],
                          help="Pilih iteratif, rekursif, atau keduanya.")

    upload = None
    if kind == "swing":
        source = st.selectbox("Dataset", DATASETS + ["Upload CSV"], index=1)
        if source == "Upload CSV":
            upload = st.file_uploader("CSV (kolom: Date, High, Low, Close)", type="csv")
        df_all, dname = get_dataframe(source, upload)
        tmin, tmax = df_all["Date"].min().date(), df_all["Date"].max().date()
        rentang = st.date_input("Rentang tanggal", value=(tmin, tmax),
                                min_value=tmin, max_value=tmax,
                                key=f"rng_{dname}_{tmin}_{tmax}",
                                help="Data yang dipakai hanya pada rentang ini.")
        if not (isinstance(rentang, (tuple, list)) and len(rentang) == 2):
            st.info("Pilih tanggal akhir pada kalender.")
            st.stop()
        tgl_awal, tgl_akhir = rentang
        tgl = df_all["Date"].dt.date
        df = df_all[(tgl >= tgl_awal) & (tgl <= tgl_akhir)].reset_index(drop=True)
        if len(df) < 2:
            st.warning("Rentang tanggal terlalu sempit (kurang dari 2 hari perdagangan).")
            st.stop()
        max_possible = len(df)
        st.caption(f"{max_possible:,} hari perdagangan dalam rentang ini".replace(",", "."))
        max_size = st.number_input(
            f"Input size maksimum m (jumlah baris, maks {max_possible})",
            1, max_possible, max_possible, step=1,
            key=f"m_{dname}_{tgl_awal}_{tgl_akhir}",
            help="Eksperimen memakai m baris pertama dari rentang tanggal terpilih.")
    else:
        df, dname, tgl_awal, tgl_akhir = None, None, None, None
        max_size = st.number_input(
            "Input size maksimum n",
            1, 10000, 35 if ALG_REK in algs else 1000, step=1,
            help=f"Rekursif naif hanya dijalankan sampai n ≤ {MAX_REKURSIF_NAIF} "
                 "(O(2ⁿ) terlalu lambat untuk n lebih besar).")
        if ALG_REK in algs and max_size > MAX_REKURSIF_NAIF:
            st.warning(f"Rekursif naif dilewati untuk n > {MAX_REKURSIF_NAIF}.")

    n_points = st.slider("Jumlah titik ukuran input", 3, 40, 15)
    repeats = st.slider("Pengulangan per pengukuran", 1, 15, 5,
                        help="Median dari beberapa pengulangan → lebih stabil.")
    jalankan = st.button("▶️ Jalankan eksperimen", type="primary", width="stretch")

# --------------------------------------------------------- landing / info
with st.expander("ℹ️ Tentang algoritma & kompleksitas", expanded=not jalankan):
    c1, c2 = st.columns(2)
    c1.markdown("""
**Alur Fibonacci retracement**
1. Hitung F(n) → rasio **61,8% ≈ F(n)/F(n+1)**, **38,2% ≈ F(n)/F(n+2)**, **23,6% ≈ F(n)/F(n+3)**
2. Cari **swing high** & **swing low** pada data harga
3. Level = `High − rasio × (High − Low)`
""")
    c2.table(pd.DataFrame({
        "Algoritma": ["fib iteratif", "fib rekursif naif", "fib rekursif + memo",
                      "swing iteratif", "swing rekursif (D&C)"],
        "Kompleksitas waktu": ["O(n)", "O(2ⁿ)", "O(n)", "O(m)", "O(m)"],
    }))

if not algs:
    st.info("Pilih minimal satu algoritma di sidebar.")
    st.stop()

if jalankan:
    sizes = make_sizes(int(max_size), n_points)
    prog = st.progress(0.0, text="Memulai …")
    if kind == "swing":
        high, low = df["High"].tolist(), df["Low"].tolist()
        res = run_experiment("swing", algs, sizes, repeats, high, low, prog)
    else:
        res = run_experiment("fib", algs, sizes, repeats, progress=prog)
    prog.empty()
    st.session_state["hasil"] = dict(res=res, kind=kind, algs=algs, dname=dname,
                                     df=df, max_size=int(max_size),
                                     tgl_awal=tgl_awal, tgl_akhir=tgl_akhir)

if "hasil" not in st.session_state:
    st.info("👈 Atur pengaturan di sidebar lalu klik **Jalankan eksperimen**.")
    st.stop()

H = st.session_state["hasil"]
res, kind, algs_used = H["res"], H["kind"], H["algs"]
cols = [a for a in algs_used if a in res.columns]

tab_tabel, tab_grafik, tab_level = st.tabs(
    ["📋 Tabel running time", "📊 Grafik running time", "💹 Level Fibonacci"])

# ----------------------------------------------------------------- tabel
with tab_tabel:
    st.subheader("Perbandingan running time")
    tampil = res.copy()
    for c in cols:
        tampil[f"{c} (ms)"] = tampil[c] * 1e3
    if ALG_ITER in cols and ALG_REK in cols:
        tampil["Rasio Rekursif/Iteratif"] = tampil[ALG_REK] / tampil[ALG_ITER]
    tampil = tampil.drop(columns=cols)
    fmt = {c: "{:.6f}" for c in tampil.columns if c.endswith("(ms)")}
    fmt["Rasio Rekursif/Iteratif"] = "{:,.1f}×"
    st.dataframe(tampil.style.format(fmt, na_rep="— (dilewati)"),
                 width="stretch", hide_index=True)
    st.download_button("⬇️ Unduh CSV", res.to_csv(index=False).encode(),
                       "hasil_running_time.csv", "text/csv")
    if ALG_REK in cols and kind == "fib" and res[ALG_REK].isna().any():
        st.caption(f"Rekursif naif dilewati untuk n > {MAX_REKURSIF_NAIF}.")

# ---------------------------------------------------------------- grafik
with tab_grafik:
    st.subheader("Grafik running time")
    cc1, cc2 = st.columns(2)
    log_y = cc1.toggle("Skala log (sumbu Y)", value=(kind == "fib" and ALG_REK in cols))
    log_x = cc2.toggle("Skala log (sumbu X)", value=False)
    long = res.melt("Input size", value_vars=cols, var_name="Algoritma",
                    value_name="detik").dropna()
    long["Running time (ms)"] = long["detik"] * 1e3
    xlabel = "n (indeks Fibonacci)" if kind == "fib" else "m (jumlah baris data)"
    chart = (alt.Chart(long).mark_line(point=True)
             .encode(x=alt.X("Input size:Q", title=xlabel,
                             scale=alt.Scale(type="log" if log_x else "linear")),
                     y=alt.Y("Running time (ms):Q",
                             scale=alt.Scale(type="log" if log_y else "linear")),
                     color=alt.Color("Algoritma:N", scale=alt.Scale(domain=[ALG_ITER, ALG_REK, ALG_MEMO], range=["#0072B2", "#D55E00", "#009E73"])),
                     strokeDash=alt.StrokeDash("Algoritma:N", legend=None, scale=alt.Scale(domain=[ALG_ITER, ALG_REK, ALG_MEMO], range=[[1, 0], [6, 3], [2, 2]])),
                     tooltip=["Algoritma", "Input size", alt.Tooltip("Running time (ms):Q", format=".6f")])
             .properties(height=420).interactive())
    st.altair_chart(chart, width="stretch")
    if kind == "fib" and ALG_REK in cols and log_y:
        st.caption("Pada skala log, garis rekursif naif yang lurus menandakan pertumbuhan eksponensial O(2ⁿ).")

    # estimasi pertumbuhan
    if len(res) >= 4:
        import numpy as np
        info = []
        for c in cols:
            d = res[["Input size", c]].dropna()
            d = d[d["Input size"] >= 5]
            if len(d) >= 3:
                sl = np.polyfit(np.log(d["Input size"]), np.log(d[c]), 1)[0]
                info.append({"Algoritma": c, "Kemiringan log-log": round(float(sl), 2)})
        if info:
            st.markdown("**Estimasi pertumbuhan** (kemiringan ≈ 1 → linear; "
                        "terus naik → bukan polinomial):")
            st.dataframe(pd.DataFrame(info), hide_index=True)

# ----------------------------------------------------------------- level
with tab_level:
    st.subheader("Level Fibonacci retracement")
    nrat = st.slider("n untuk menurunkan rasio (F(n)/F(n+k))", 10, 40, 30)
    rat = alg.rasio_fibonacci(nrat)
    if kind == "swing":
        d = H["df"].head(H["max_size"]).reset_index(drop=True)
        hi, lo = alg.swing_iter(d["High"].tolist(), d["Low"].tolist())
        i_hi, i_lo = int(d["High"].idxmax()), int(d["Low"].idxmin())
        naik = i_lo < i_hi          # low terjadi sebelum high -> tren naik
        tgl_hi, tgl_lo = d["Date"].iloc[i_hi].date(), d["Date"].iloc[i_lo].date()
        lv, rt = alg.level_retracement(hi, lo, nrat, uptrend=naik)
        m1, m2, m3 = st.columns(3)
        m1.metric("Swing high", f"{hi:,.2f}", str(tgl_hi), delta_color="off")
        m2.metric("Swing low", f"{lo:,.2f}", str(tgl_lo), delta_color="off")
        m3.metric("Arah tren", "Naik ↗" if naik else "Turun ↘")
        st.caption("Tren naik: Level = High − rasio × (High − Low). "
                   "Tren turun: Level = Low + rasio × (High − Low)."
                   if naik else
                   "Tren turun: Level = Low + rasio × (High − Low). "
                   "Tren naik: Level = High − rasio × (High − Low).")
        tbl = pd.DataFrame({
            "Level": list(lv),
            "Rasio": [f"{rt[k]:.4f}" for k in lv],
            "Sumber rasio": ["Tambahan (bukan deret Fibonacci)" if k in ("50%", "78.6%")
                             else "Deret Fibonacci" for k in lv],
            "Harga": [round(v, 2) for v in lv.values()]})
        st.dataframe(tbl, hide_index=True)
        base = alt.Chart(d).mark_line(color="#8a8f98", strokeWidth=1.5).encode(
            x=alt.X("Date:T", title="Tanggal"),
            y=alt.Y("Close:Q", scale=alt.Scale(zero=False), title="Harga penutupan"))
        nama = ["Swing high"] + list(lv) + ["Swing low"]
        harga = [hi] + list(lv.values()) + [lo]
        lines = pd.DataFrame({"Level": nama, "Harga": harga})
        warna = ["#d62728", "#56b4e9", "#0072b2", "#e69f00", "#cc79a7", "#9467bd", "#2ca02c"]
        rules = alt.Chart(lines).mark_rule(strokeDash=[5, 4], strokeWidth=1.6).encode(
            y="Harga:Q",
            color=alt.Color("Level:N", sort=nama, legend=alt.Legend(title="Level"),
                            scale=alt.Scale(domain=nama, range=warna)),
            tooltip=["Level", alt.Tooltip("Harga:Q", format=".2f")])
        st.altair_chart((base + rules).properties(height=420).interactive(),
                        width="stretch")
        st.caption(f"Dataset {H['dname']} · {d['Date'].iloc[0].date()} s/d "
                   f"{d['Date'].iloc[-1].date()} · {len(d)} baris.")
    else:
        st.write("Rasio hasil turunan deret Fibonacci:")
        st.dataframe(pd.DataFrame({"Level": list(rat),
                                   "Rasio": [round(v, 6) for v in rat.values()]}),
                     hide_index=True)
        st.info("Pilih eksperimen **Cari swing high/low** untuk melihat level pada data harga.")

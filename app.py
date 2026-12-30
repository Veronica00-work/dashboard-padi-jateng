from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

HIJAU, EMAS, ABU = "#2F6B3A", "#C79A1E", "#A7B09E"
DATA = Path(__file__).parent / "data_dashboard_padi.xlsx"

st.set_page_config(page_title="Dashboard Padi Jawa Tengah", page_icon="🌾", layout="wide")


@st.cache_data
def muat():
    return pd.read_excel(DATA, sheet_name=None, dtype={"kode_kabkota": str})


def angka(x, desimal=0):
    """Format angka gaya Indonesia: 1.234,5"""
    return f"{x:,.{desimal}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def tampil(fig, tinggi=420):
    fig.update_layout(height=tinggi, margin=dict(l=0, r=0, t=30, b=0),
                      legend=dict(orientation="h", y=1.1, title=None), separators=",.")
    st.plotly_chart(fig, width="stretch")


d = muat()
wil, thn, bps, iklim = d["Wilayah"], d["Tahunan"], d["BPS_Detail"], d["Iklim_Bulanan"]

st.title("🌾 Produksi padi Jawa Tengah")
st.caption("Data BPS 2018–2025 dan prediksi 2026 (model Random Forest). Satuan produksi: ton GKG.")

aktual = thn.loc[thn.tahun == 2025, "produksi_aktual"].iloc[0]
prediksi = thn.loc[thn.tahun == 2026, "produksi_prediksi"].iloc[0]
a, b, c = st.columns(3)
a.metric("Produksi aktual 2025", f"{angka(aktual / 1e6, 2)} juta ton")
b.metric("Prediksi 2026", f"{angka(prediksi / 1e6, 2)} juta ton",
         f"{angka((prediksi / aktual - 1) * 100, 2)}% dari 2025")
c.metric("Kabupaten/kota", len(wil))

t1, t2, t3, t4 = st.tabs(["Tren provinsi", "Wilayah", "Iklim", "Model & data"])

with t1:
    fig = go.Figure()
    fig.add_bar(x=thn.tahun, y=thn.produksi_aktual, name="Aktual", marker_color=HIJAU)
    p = thn[thn.tahun == 2026]
    fig.add_bar(x=p.tahun, y=p.produksi_prediksi, name="Prediksi", marker_color=EMAS)
    fig.update_yaxes(title="Ton GKG")
    tampil(fig)
    kiri, kanan = st.columns(2)
    for kolom, nama, judul in [(kiri, "total_luas_panen", "Luas panen (ha)"),
                               (kanan, "produktivitas", "Produktivitas (ton/ha)")]:
        with kolom:
            st.subheader(judul)
            f = px.line(thn.dropna(subset=[nama]), x="tahun", y=nama, markers=True,
                        color_discrete_sequence=[HIJAU])
            f.update_layout(xaxis_title=None, yaxis_title=None)
            tampil(f, 280)

with t2:
    pilih = st.multiselect("Segmen", sorted(wil.segmen.unique()), default=sorted(wil.segmen.unique()))
    w = wil[wil.segmen.isin(pilih)]
    if w.empty:
        st.info("Pilih minimal satu segmen.")
    else:
        st.subheader("Prediksi produksi 2026 per wilayah")
        f = px.bar(w.sort_values("prediksi_2026"), x="prediksi_2026", y="nama", color="segmen",
                   orientation="h", color_discrete_map={"Sentra utama": HIJAU, "Wilayah lainnya": ABU},
                   labels={"prediksi_2026": "Ton GKG", "nama": ""})
        f.update_yaxes(categoryorder="total ascending")
        tampil(f, max(320, 24 * len(w) + 80))
        kolom = {"nama": "Wilayah", "segmen": "Segmen", "produksi_2025": "Produksi 2025",
                 "prediksi_2026": "Prediksi 2026", "perubahan_ton": "Perubahan (ton)",
                 "backtest_2025": "Backtest 2025", "error_persen": "Error backtest (%)"}
        tabel = w[list(kolom)].rename(columns=kolom)
        st.dataframe(tabel, hide_index=True, width="stretch")
        st.download_button("Unduh tabel (CSV)", tabel.to_csv(index=False), "wilayah_padi.csv", "text/csv")

    st.subheader("Riwayat satu wilayah")
    nama = st.selectbox("Kabupaten/kota", sorted(bps.nama.unique()), key="riwayat")
    ukuran = st.radio("Ukuran", ["produksi_ton_gkg", "luas_panen_ha", "produktivitas_ton_ha"], horizontal=True,
                      format_func={"produksi_ton_gkg": "Produksi (ton)", "luas_panen_ha": "Luas panen (ha)",
                                   "produktivitas_ton_ha": "Produktivitas (ton/ha)"}.get)
    f = px.line(bps[bps.nama == nama].sort_values("tahun"), x="tahun", y=ukuran, markers=True,
                color_discrete_sequence=[HIJAU])
    f.update_layout(xaxis_title=None, yaxis_title=None)
    tampil(f, 300)

with t3:
    nama = st.selectbox("Kabupaten/kota", sorted(iklim.nama.unique()), key="iklim")
    i = iklim[iklim.nama == nama].sort_values("bulan")
    for kol, judul, warna in [("curah_hujan_mm", "Curah hujan (mm)", "#3B7EA1"),
                              ("suhu_c", "Suhu (°C)", "#B5562F"), ("ndvi", "NDVI (kehijauan tanaman)", HIJAU)]:
        st.subheader(judul)
        f = px.line(i, x="bulan", y=kol, color_discrete_sequence=[warna])
        f.update_layout(xaxis_title=None, yaxis_title=None)
        tampil(f, 240)
    st.subheader("Indeks ENSO (ONI)")
    st.caption("Di atas +0,5 mengarah ke El Niño, di bawah −0,5 ke La Niña.")
    f = px.bar(d["ONI"], x="bulan", y="oni_anom", color_discrete_sequence=[EMAS])
    f.update_layout(xaxis_title=None, yaxis_title=None)
    tampil(f, 260)

with t4:
    st.subheader("Perbandingan model")
    st.dataframe(d["Model"], hide_index=True, width="stretch")
    st.info("MAPE Random Forest dan GBT di atas 100%, kemungkinan karena wilayah berproduksi sangat kecil. "
            "Pada data validasi, MAE Moving Average juga sedikit lebih rendah daripada Random Forest.")
    st.subheader("Kualitas data")
    st.dataframe(d["Kualitas_Data"], hide_index=True, width="stretch")

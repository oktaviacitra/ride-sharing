from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from matplotlib.patches import Patch

# ---------- Pengaturan ----------
st.set_page_config(page_title="Dashboard Bike Sharing", page_icon="🚲", layout="wide")

BASE_DIR = Path(__file__).parent
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#c4c4c4"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
          "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
SEASONS = ["Spring", "Summer", "Fall", "Winter"]
WEATHER = {"Clear": "Cerah", "Mist": "Berkabut",
           "Light rain/snow": "Hujan/salju ringan"}
DAY_TYPES = {"Working day": "Hari kerja", "Non-working day": "Hari libur"}
DAY_COLORS = {"Hari kerja": BLUE, "Hari libur": ORANGE}
LEVELS = ["Rendah", "Sedang", "Tinggi"]
LEVEL_COLORS = {"Rendah": "#b5d3f5", "Sedang": "#6aa8ea", "Tinggi": "#1b5fad"}
AS_NOTEBOOK = "Sesuai notebook"

plt.rcParams.update({
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.titlepad": 14,
    "axes.axisbelow": True,
    "grid.color": "#e8e8e8",
})


# ---------- Fungsi bantu ----------
@st.cache_data
def load_data():
    """Muat data bersih yang disimpan dari notebook."""
    day = pd.read_csv("https://raw.githubusercontent.com/oktaviacitra/ride-sharing/refs/heads/main/main_data.csv", parse_dates=["dteday"])
    hour = pd.read_csv("https://raw.githubusercontent.com/oktaviacitra/ride-sharing/refs/heads/main/hour_data.csv", parse_dates=["dteday"])
    for df in (day, hour):
        df["day_type"] = df["day_type"].map(DAY_TYPES)
    return day, hour


def format_id(value, decimals=0, sign=""):
    """Format angka Indonesia: titik untuk ribuan, koma untuk desimal."""
    return f"{value:{sign},.{decimals}f}".translate(str.maketrans(",.", ".,"))


def format_hours(hours):
    """Ubah daftar jam menjadi rentang, misalnya [8, 16, 17] -> 08:00, 16:00–17:00."""
    ranges = []
    for hour in sorted(hours):
        if ranges and hour == ranges[-1][1] + 1:
            ranges[-1][1] = hour
        else:
            ranges.append([hour, hour])
    # Gabungkan rentang yang melewati tengah malam, misalnya 22:00–06:00
    if len(ranges) > 1 and ranges[0][0] == 0 and ranges[-1][1] == 23:
        ranges[0][0] = ranges.pop()[0]
    return ", ".join(f"{a:02d}:00" if a == b else f"{a:02d}:00–{b:02d}:00"
                     for a, b in ranges) or "tidak ada"


def finish(fig, ax, title, xlabel, ylabel, headroom=1.15):
    """Tambahkan judul, label sumbu, dan garis bantu, lalu tampilkan grafik."""
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, ax.dataLim.y1 * headroom)
    ax.yaxis.set_major_formatter(lambda value, _: format_id(value))
    ax.grid(axis="y")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)


def bar_chart(data, highlight, title, xlabel, ylabel, figsize=(10, 4.5)):
    """Bar chart dengan label nilai; kategori penting berwarna biru."""
    colors = [BLUE if i in highlight else GRAY for i in data.index]
    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.bar([str(i) for i in data.index], data.values, color=colors, width=0.7)
    ax.bar_label(bars, labels=[format_id(v) for v in data.values], padding=3)
    finish(fig, ax, title, xlabel, ylabel)


def show_table(df, formats):
    """Tampilkan tabel angka di dalam bagian yang bisa dibuka."""
    with st.expander("Lihat tabel"):
        st.dataframe(df.style.format(formats), hide_index=True)


day_df, hour_df = load_data()
first_date = day_df["dteday"].min().date()
last_date = day_df["dteday"].max().date()

# ---------- Filter di panel kiri ----------
with st.sidebar:
    st.header("🚲 Filter")
    period = st.selectbox("Periode", [AS_NOTEBOOK, "2011–2012", "2012", "2011", "Pilih tanggal"])
    start, end = pd.Timestamp(first_date), pd.Timestamp(last_date)

    if period in ("2011", "2012"):
        start, end = pd.Timestamp(f"{period}-01-01"), pd.Timestamp(f"{period}-12-31")
    elif period == "Pilih tanggal":
        dates = st.date_input("Rentang tanggal", value=(first_date, last_date),
                              min_value=first_date, max_value=last_date)
        if len(dates) != 2:
            st.info("Pilih tanggal akhir.")
            st.stop()
        start, end = pd.Timestamp(dates[0]), pd.Timestamp(dates[1])

    st.caption(f"**{AS_NOTEBOOK}** memakai periode yang tertulis pada setiap pertanyaan bisnis. "
               "Pertanyaan 2 dan 8 selalu membandingkan 2011 dengan 2012, "
               "jadi tidak mengikuti filter.")
    st.caption("**Hari libur** berarti akhir pekan dan hari libur nasional.")


def select(df, notebook_period):
    """Ambil data sesuai filter dan kembalikan juga keterangan periodenya."""
    if period == AS_NOTEBOOK:
        if notebook_period == "2012":
            return df[df["year"] == 2012], "2012"
        return df, "2011–2012"
    label = f"{start:%d/%m/%Y}–{end:%d/%m/%Y}" if period == "Pilih tanggal" else period
    return df[df["dteday"].between(start, end)], label


# ---------- Judul dan ringkasan ----------
day_all, all_label = select(day_df, "2011–2012")

st.title("Dashboard Bike Sharing")
st.write(f"Penyewaan sepeda Capital Bikeshare, Washington D.C. Periode ringkasan: **{all_label}**")

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total penyewaan", format_id(day_all["cnt"].sum()))
col2.metric("Rata-rata per hari", format_id(day_all["cnt"].mean()))
col3.metric("Penyewaan casual", format_id(day_all["casual"].sum()))
col4.metric("Penyewaan registered", format_id(day_all["registered"].sum()))

tab_time, tab_weather, tab_user, tab_demand, tab_summary = st.tabs(
    ["Waktu", "Cuaca & musim", "Tipe pengguna", "Analisis lanjutan", "Kesimpulan"])

# ---------- Tab 1: waktu ----------
with tab_time:
    st.subheader("1. Jam berapa penyewaan tertinggi di hari kerja dan hari libur?")
    hour_q1, label = select(hour_df, "2012")
    q1 = hour_q1.groupby(["hr", "day_type"])["cnt"].mean().unstack("day_type")
    q1 = q1[[d for d in DAY_COLORS if d in q1]]

    fig, ax = plt.subplots(figsize=(11, 5))
    peaks = []
    for day_type in q1:
        series, color = q1[day_type], DAY_COLORS[day_type]
        top3 = series.nlargest(3)
        peak = series.idxmax()
        ax.plot(series.index, series.values, color=color, linewidth=2, label=day_type)
        ax.scatter(top3.index, top3.values, color=color, edgecolor="white", s=80, zorder=3)
        ax.annotate(f"{peak:02d}:00 ({format_id(series[peak])})", (peak, series[peak]),
                    xytext=(0, 10), textcoords="offset points", ha="center", fontweight="bold")
        peaks.append(f"**{day_type}:** 3 jam tertinggi adalah {format_hours(top3.index)}, "
                     f"dengan puncak {format_id(series[peak])} penyewaan per jam.")
    ax.set_xticks(range(0, 24, 2))
    ax.legend(frameon=False, loc="upper left")
    finish(fig, ax, f"Rata-rata penyewaan per jam, {label} (titik = 3 jam tertinggi)",
           "Jam", "Rata-rata penyewaan per jam")
    st.markdown("\n".join(f"- {text}" for text in peaks))
    q1_table = q1.reset_index().rename(columns={"hr": "Jam"})
    q1_table["Jam"] = q1_table["Jam"].map("{:02d}:00".format)
    show_table(q1_table, {d: lambda v: format_id(v, 1) for d in q1})

    st.divider()
    st.subheader("2. Berapa pertumbuhan penyewaan tiap bulan dari 2011 ke 2012?")
    q2 = day_df.pivot_table(index="mnth", columns="year", values="cnt", aggfunc="sum")
    q2.index = MONTHS
    q2["gap"] = q2[2012] - q2[2011]
    q2["growth"] = q2["gap"] / q2[2011] * 100
    total_growth = (q2[2012].sum() / q2[2011].sum() - 1) * 100

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(q2.index, q2[2011], color=GRAY, width=0.7, label="2011")
    top = ax.bar(q2.index, q2["gap"], bottom=q2[2011], color=BLUE, width=0.7,
                 edgecolor="white", label="Tambahan pada 2012")
    ax.bar_label(top, labels=[f"+{format_id(p)}%" for p in q2["growth"]], padding=3)
    ax.legend(frameon=False, loc="upper left", ncols=2)
    finish(fig, ax, "Penyewaan naik di semua bulan dari 2011 ke 2012",
           "Bulan (tinggi batang = total 2012)", "Total penyewaan", headroom=1.25)
    st.markdown(
        f"- Total penyewaan setahun naik **{format_id(total_growth, 1)}%**.\n"
        f"- Kenaikan tertinggi terjadi pada {q2['growth'].idxmax()} "
        f"({format_id(q2['growth'].max(), 1)}%) dan terendah pada {q2['growth'].idxmin()} "
        f"({format_id(q2['growth'].min(), 1)}%).")
    q2_table = pd.DataFrame({"Bulan": q2.index, "2011": q2[2011].values, "2012": q2[2012].values,
                             "Selisih": q2["gap"].values, "Kenaikan (%)": q2["growth"].values})
    show_table(q2_table, {"2011": format_id, "2012": format_id, "Selisih": format_id,
                          "Kenaikan (%)": lambda v: format_id(v, 1)})

    st.divider()
    st.subheader("3. Bulan apa yang paling sepi?")
    day_q3, label = select(day_df, "2011–2012")
    q3 = day_q3.groupby("mnth")["cnt"].mean()
    q3.index = [MONTHS[m - 1] for m in q3.index]
    lowest = q3.nsmallest(3)
    bar_chart(q3, list(lowest.index),
              f"Rata-rata penyewaan harian per bulan, {label} (biru = 3 terendah)",
              "Bulan", "Rata-rata penyewaan per hari", figsize=(11, 4.5))
    st.markdown("- Bulan paling sepi: " + ", ".join(
        f"**{month}** ({format_id(value)} per hari)" for month, value in lowest.items()) + ".")

# ---------- Tab 2: cuaca dan musim ----------
with tab_weather:
    st.subheader("4. Seberapa besar penurunan saat hujan/salju ringan?")
    day_q4, label = select(day_df, "2011–2012")
    q4 = day_q4.groupby("weather_label")["cnt"].agg(["mean", "count"])
    q4 = q4.reindex(list(WEATHER)).dropna().rename(index=WEATHER)
    q4_plot = q4["mean"].copy()
    q4_plot.index = [f"{name}\n({n:.0f} hari)" for name, n in q4["count"].items()]
    bar_chart(q4_plot, [i for i in q4_plot.index if not i.startswith("Berkabut")],
              f"Rata-rata penyewaan harian menurut cuaca, {label}",
              "Cuaca (jumlah hari)", "Rata-rata penyewaan per hari")
    if {"Cerah", "Hujan/salju ringan"} <= set(q4.index):
        clear, rain = q4.loc["Cerah", "mean"], q4.loc["Hujan/salju ringan", "mean"]
        n_rain = int(q4.loc["Hujan/salju ringan", "count"])
        st.markdown(
            f"- Rata-rata penyewaan saat hujan/salju ringan ({format_id(rain)}) berbeda "
            f"**{format_id((rain / clear - 1) * 100, 1, '+')}%** dari saat cerah ({format_id(clear)}).\n"
            f"- Data hujan/salju ringan hanya {n_rain} hari, jadi baca hasilnya dengan hati-hati.")
    else:
        st.info("Tidak ada data cuaca cerah atau hujan/salju ringan pada periode ini.")

    st.divider()
    st.subheader("5. Pada suhu berapa penyewaan tertinggi?")
    day_q5, label = select(day_df, "2011–2012")
    temp_bin = pd.cut(day_q5["temp_c"], bins=[0, 10, 15, 20, 25, 30, 41],
                      labels=["≤10", "10–15", "15–20", "20–25", "25–30", ">30"])
    q5 = day_q5.groupby(temp_bin, observed=True)["cnt"].mean()
    is_off = day_q5["day_type"] == "Hari libur"
    q5_casual = day_q5[is_off].groupby(temp_bin[is_off], observed=True)["casual"].mean()

    left, right = st.columns(2)
    with left:
        bar_chart(q5, [q5.idxmax()], "Semua pengguna, semua hari",
                  "Suhu rata-rata harian (°C)", "Rata-rata penyewaan per hari", figsize=(6.5, 4.2))
    with right:
        if q5_casual.empty:
            st.info("Tidak ada hari libur pada periode ini.")
        else:
            bar_chart(q5_casual, [q5_casual.idxmax()], "Pengguna casual di hari libur",
                      "Suhu rata-rata harian (°C)", "Rata-rata casual per hari", figsize=(6.5, 4.2))
    text = (f"- Periode {label}: penyewaan tertinggi terjadi pada suhu **{q5.idxmax()}°C** "
            f"({format_id(q5.max())} per hari).")
    if not q5_casual.empty:
        text += (f"\n- Pengguna casual di hari libur paling ramai pada suhu "
                 f"**{q5_casual.idxmax()}°C** ({format_id(q5_casual.max())} per hari).")
    st.markdown(text)

    st.divider()
    st.subheader("6. Berapa selisih musim tertinggi dan terendah?")
    day_q6, label = select(day_df, "2012")
    q6 = day_q6.groupby("season_label")["cnt"].mean().reindex(SEASONS).dropna()
    bar_chart(q6, [q6.idxmax(), q6.idxmin()],
              f"Rata-rata penyewaan harian menurut musim, {label} (biru = tertinggi dan terendah)",
              "Musim (nama sesuai Readme dataset)", "Rata-rata penyewaan per hari")
    if len(q6) > 1:
        st.markdown(f"- **{q6.idxmax()}** ({format_id(q6.max())}) dan **{q6.idxmin()}** "
                    f"({format_id(q6.min())}) berselisih **{format_id(q6.max() - q6.min())}** "
                    "penyewaan per hari.")
    st.caption("Nama musim di dataset berbeda dari kalender umum. Spring: 21 Des–20 Mar, "
               "Summer: 21 Mar–20 Jun, Fall: 21 Jun–22 Sep, Winter: 23 Sep–20 Des.")

# ---------- Tab 3: tipe pengguna ----------
with tab_user:
    st.subheader("7. Apa beda pengguna casual dan registered di hari kerja dan hari libur?")
    day_q7, label = select(day_df, "2012")
    q7 = day_q7.groupby("day_type")[["casual", "registered"]].mean().T
    q7 = q7[[d for d in DAY_COLORS if d in q7]]

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for day_type in q7:
        offset = -0.19 if day_type == "Hari kerja" else 0.19
        bars = ax.bar([x + offset for x in range(2)], q7[day_type], width=0.36,
                      color=DAY_COLORS[day_type], label=day_type)
        ax.bar_label(bars, labels=[format_id(v) for v in q7[day_type]], padding=3)
    ax.set_xticks(range(2), ["Casual", "Registered"])
    ax.legend(frameon=False, loc="upper left")
    finish(fig, ax, f"Rata-rata penyewaan harian menurut tipe pengguna, {label}",
           "Tipe pengguna", "Rata-rata penyewaan per hari")
    if q7.shape[1] == 2:
        change = (q7["Hari libur"] / q7["Hari kerja"] - 1) * 100
        st.markdown(f"- Di hari libur, penyewaan casual berubah "
                    f"**{format_id(change['casual'], 1, '+')}%** dan registered "
                    f"**{format_id(change['registered'], 1, '+')}%** dibanding hari kerja.")

    st.divider()
    st.subheader("8. Bagaimana proporsi casual berubah dari 2011 ke 2012?")
    monthly = day_df.groupby(["mnth", "year"])[["casual", "cnt"]].sum()
    q8 = (monthly["casual"] / monthly["cnt"] * 100).unstack("year")
    q8.index = MONTHS
    q8["change"] = q8[2012] - q8[2011]
    yearly = day_df.groupby("year")[["casual", "cnt"]].sum()
    share = yearly["casual"] / yearly["cnt"] * 100

    fig, ax = plt.subplots(figsize=(11, 5))
    for year, other, color in [(2011, 2012, ORANGE), (2012, 2011, BLUE)]:
        ax.plot(q8.index, q8[year], color=color, linewidth=2, marker="o", label=str(year))
        for x, (month, value) in enumerate(q8[year].items()):
            above = value > q8.loc[month, other]
            ax.annotate(format_id(value, 1), (x, value), xytext=(0, 8 if above else -16),
                        textcoords="offset points", ha="center", fontsize=9)
    ax.legend(frameon=False, loc="upper left")
    finish(fig, ax, "Proporsi casual turun di 9 bulan, tetapi naik pada Januari dan Desember",
           "Bulan", "Proporsi penyewaan casual (%)")
    st.markdown(
        f"- Setahun penuh, proporsi casual turun dari **{format_id(share[2011], 1)}%** (2011) "
        f"menjadi **{format_id(share[2012], 1)}%** (2012).\n"
        f"- Penurunan terbesar terjadi pada {q8['change'].idxmin()} "
        f"({format_id(-q8['change'].min(), 1)} poin persentase). Juni hampir tidak berubah.")
    q8_table = pd.DataFrame({"Bulan": q8.index, "2011 (%)": q8[2011].values,
                             "2012 (%)": q8[2012].values, "Perubahan (poin)": q8["change"].values})
    show_table(q8_table, {"2011 (%)": lambda v: format_id(v, 1), "2012 (%)": lambda v: format_id(v, 1),
                          "Perubahan (poin)": lambda v: format_id(v, 1, "+")})

    st.divider()
    st.subheader("9. Jam berapa pengguna casual paling aktif di hari libur?")
    hour_q9, label = select(hour_df, "2012")
    q9 = hour_q9[hour_q9["day_type"] == "Hari libur"].groupby("hr")["casual"].mean()
    if q9.empty:
        st.info("Tidak ada hari libur pada periode ini.")
    else:
        top3, peak = q9.nlargest(3), q9.idxmax()
        fig, ax = plt.subplots(figsize=(10, 4.5))
        ax.plot(q9.index, q9.values, color=BLUE, linewidth=2)
        ax.scatter(top3.index, top3.values, color=BLUE, edgecolor="white", s=80, zorder=3)
        ax.annotate(f"{peak:02d}:00 ({format_id(q9[peak])})", (peak, q9[peak]),
                    xytext=(0, 10), textcoords="offset points", ha="center", fontweight="bold")
        ax.set_xticks(range(0, 24, 2))
        finish(fig, ax, f"Penyewaan casual per jam di hari libur, {label} (titik = 3 tertinggi)",
               "Jam", "Rata-rata casual per jam")
        st.markdown(f"- Tiga jam teraktif: **{format_hours(top3.index)}**, mencakup "
                    f"{format_id(top3.sum() / q9.sum() * 100, 1)}% penyewaan casual dalam sehari.")

# ---------- Tab 4: analisis lanjutan (binning) ----------
with tab_demand:
    st.subheader("10. Jam mana yang permintaannya rendah, sedang, dan tinggi?")
    st.write("Rata-rata penyewaan per jam dibagi menjadi tiga rentang sama lebar (binning), "
             "tanpa machine learning. Batas dari semua hari dipakai juga untuk hari kerja "
             "dan hari libur agar bisa dibandingkan.")
    hour_q10, label = select(hour_df, "2012")
    all_days = hour_q10.groupby("hr")["cnt"].mean()
    _, edges = pd.cut(all_days, bins=3, retbins=True)
    limits = [-1, edges[1], edges[2], float("inf")]

    options = ["Semua hari"] + [d for d in DAY_COLORS if d in set(hour_q10["day_type"])]
    choice = st.radio("Jenis hari", options, horizontal=True)
    q10 = (all_days if choice == "Semua hari" else
           hour_q10[hour_q10["day_type"] == choice].groupby("hr")["cnt"].mean())
    demand = pd.cut(q10, bins=limits, labels=LEVELS)

    fig, ax = plt.subplots(figsize=(11, 5))
    bars = ax.bar(q10.index, q10.values, width=0.8, color=[LEVEL_COLORS[v] for v in demand])
    ax.bar_label(bars, labels=[format_id(v) for v in q10], padding=2, fontsize=8)
    ax.set_xticks(range(24))
    ax.legend(handles=[Patch(color=c, label=name) for name, c in LEVEL_COLORS.items()],
              title="Tingkat permintaan", frameon=False, loc="upper left")
    finish(fig, ax, f"Tingkat permintaan per jam, {choice.lower()}, {label}",
           "Jam", "Rata-rata penyewaan per jam")
    st.markdown("\n".join(f"- **{level}:** {format_hours(q10.index[demand == level])}"
                          for level in reversed(LEVELS)))
    st.caption(f"Batas: Rendah ≤ {format_id(edges[1])} < Sedang ≤ {format_id(edges[2])} < Tinggi "
               "penyewaan per jam.")

# ---------- Tab 5: kesimpulan ----------
with tab_summary:
    st.caption("Kesimpulan memakai periode pada setiap pertanyaan bisnis, jadi tidak mengikuti filter.")
    st.subheader("Kesimpulan")
    st.markdown("""
1. **Jam puncak:** Pada 2012, hari kerja memuncak pada 17:00 (654 per jam), 18:00 (615), dan 08:00 (600). Hari libur memuncak pada 12:00–14:00 (448–459).
2. **Pertumbuhan:** Penyewaan 2012 naik 64,9% dibanding 2011, tertinggi pada Maret (157,4%) dan terendah pada Juni (41,3%).
3. **Bulan sepi:** Januari (2.176 per hari), Februari (2.655), dan Desember (3.404).
4. **Cuaca:** Penyewaan saat hujan/salju ringan 63% lebih rendah daripada saat cerah, tetapi datanya hanya 21 hari.
5. **Suhu:** Penyewaan tertinggi pada 25–30°C (5.726 per hari). Pengguna casual di hari libur paling ramai pada 20–25°C (2.152 per hari).
6. **Musim:** Pada 2012, Fall (6.824 per hari) dan Spring (3.531) berselisih 3.293 penyewaan per hari.
7. **Tipe pengguna:** Pada 2012, penyewaan casual 118,9% lebih tinggi di hari libur, sedangkan registered 26,7% lebih rendah.
8. **Proporsi casual:** Turun di sembilan bulan, terbesar pada Juli (25,8% menjadi 20,5%). Naik pada Januari dan Desember, serta tetap pada Juni. Setahun penuh turun dari 19,9% menjadi 18,2%.
9. **Jam aktif casual:** Di hari libur 2012, paling aktif pada 13:00–15:00.
10. **Tingkat permintaan 2012:** Tinggi pada 08:00 dan 16:00–19:00; sedang pada 07:00, 09:00–15:00, dan 20:00–21:00; rendah pada 22:00–06:00.
""")
    st.subheader("Rekomendasi")
    st.markdown("""
1. **Redistribusi sepeda:** Selesaikan sebelum 08:00 dan 17:00 di hari kerja, serta sebelum 11:00 di hari libur.
2. **Jadwal petugas:** Tempatkan petugas terbanyak pada 08:00 dan 17:00–19:00 di hari kerja, serta 11:00–17:00 di hari libur. Kurangi pada 22:00–06:00.
3. **Perawatan dan kapasitas:** Jadwalkan perawatan besar pada Desember–Februari, dan siapkan tambahan sepeda sebelum 21 Juni (awal Fall menurut dataset).
4. **Promosi keanggotaan:** Tawarkan kepada pengguna casual di hari libur pukul 13:00–15:00, utamakan hari bersuhu 20–30°C.
5. **Hari hujan:** Kurangi sepeda yang disiapkan saat hujan/salju ringan, mulai dari uji coba kecil karena datanya terbatas.
""")

st.caption("Sumber: Bike Sharing Dataset (Fanaee-T & Gama, 2013)")

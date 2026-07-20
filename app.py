"""
Peta Interaktif Keadilan Spasial & Titik Kumpul Evakuasi Banjir DKI Jakarta
============================================================================
UAS Sistem Informasi Geografis - Soal No. 1
Tools: Streamlit + Folium (Low-Code)

CARA PAKAI DENGAN DATA ASLI:
Ganti isi fungsi load_data() di bawah agar membaca file GeoJSON hasil
export dari QGIS (File > Export > Save Features As... > GeoJSON), contoh:

    gdf_tke = gpd.read_file("data/TKE.geojson")

Selama file belum tersedia, script ini otomatis memakai DATA CONTOH
(dummy) di wilayah rawan banjir Jakarta Barat (sekitar Kali Angke:
Kapuk Muara, Rawa Buaya, Cengkareng) supaya aplikasi tetap bisa
dijalankan dan di-deploy untuk keperluan demo/screenshot.
"""

import json
import os

import folium
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Peta Evakuasi Banjir DKI Jakarta", layout="wide")

DATA_DIR = "data"


# ----------------------------------------------------------------------
# 1. LOAD DATA (ganti dengan file GeoJSON asli hasil export QGIS Anda)
# ----------------------------------------------------------------------
def load_geojson(filename, fallback):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return fallback


def dummy_tke():
    pts = [
        {"nama": "SDN Kapuk 05", "tipe": "Sekolah", "kapasitas": 300, "lon": 106.732, "lat": -6.128},
        {"nama": "Masjid Jami Nurul Iman Rawa Buaya", "tipe": "Masjid", "kapasitas": 450, "lon": 106.748, "lat": -6.155},
        {"nama": "SMPN 205 Cengkareng", "tipe": "Sekolah", "kapasitas": 380, "lon": 106.718, "lat": -6.141},
    ]
    feats = [{
        "type": "Feature",
        "properties": {"nama": p["nama"], "tipe": p["tipe"], "kapasitas": p["kapasitas"]},
        "geometry": {"type": "Point", "coordinates": [p["lon"], p["lat"]]},
    } for p in pts]
    return {"type": "FeatureCollection", "features": feats}


def dummy_buffer_tke():
    # Buffer sederhana (kotak) sekitar tiap titik TKE sbg ilustrasi radius 1 km
    tke = dummy_tke()
    d = 0.009  # ~1 km
    feats = []
    for f in tke["features"]:
        lon, lat = f["geometry"]["coordinates"]
        ring = [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]
        feats.append({"type": "Feature", "properties": {"nama": f["properties"]["nama"]},
                       "geometry": {"type": "Polygon", "coordinates": [ring]}})
    return {"type": "FeatureCollection", "features": feats}


def dummy_zona_banjir():
    poly = [[106.700, -6.170], [106.770, -6.170], [106.770, -6.110], [106.700, -6.110], [106.700, -6.170]]
    return {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"nama": "Zona Rawan Banjir Jakarta Barat (DAS Kali Angke)"},
         "geometry": {"type": "Polygon", "coordinates": [poly]}}
    ]}


def dummy_blank_spot():
    rws = [
        {"nama_rw": "RW 03 Kel. Kapuk Muara", "lansia": 78, "difabel": 15, "status": "Blank Spot",
         "poly": [[106.735, -6.125], [106.743, -6.125], [106.743, -6.117], [106.735, -6.117], [106.735, -6.125]]},
        {"nama_rw": "RW 07 Kel. Rawa Buaya", "lansia": 55, "difabel": 9, "status": "Blank Spot",
         "poly": [[106.750, -6.158], [106.757, -6.158], [106.757, -6.150], [106.750, -6.150], [106.750, -6.158]]},
    ]
    feats = [{
        "type": "Feature",
        "properties": {"nama_rw": r["nama_rw"], "lansia": r["lansia"], "difabel": r["difabel"], "status": r["status"]},
        "geometry": {"type": "Polygon", "coordinates": [r["poly"]]},
    } for r in rws]
    return {"type": "FeatureCollection", "features": feats}


def dummy_populasi_rentan():
    rws = [
        {"nama_rw": "RW 03 Kel. Kapuk Muara", "lansia": 78, "difabel": 15, "status": "Blank Spot", "total": 93,
         "poly": [[106.735, -6.125], [106.743, -6.125], [106.743, -6.117], [106.735, -6.117], [106.735, -6.125]]},
        {"nama_rw": "RW 07 Kel. Rawa Buaya", "lansia": 55, "difabel": 9, "status": "Blank Spot", "total": 64,
         "poly": [[106.750, -6.158], [106.757, -6.158], [106.757, -6.150], [106.750, -6.150], [106.750, -6.158]]},
        {"nama_rw": "RW 01 Kel. Kedoya Utara", "lansia": 25, "difabel": 4, "status": "Terlayani", "total": 29,
         "poly": [[106.765, -6.178], [106.772, -6.178], [106.772, -6.170], [106.765, -6.170], [106.765, -6.178]]},
    ]
    feats = [{
        "type": "Feature",
        "properties": {"nama_rw": r["nama_rw"], "lansia": r["lansia"], "difabel": r["difabel"],
                       "status": r["status"], "total": r["total"]},
        "geometry": {"type": "Polygon", "coordinates": [r["poly"]]},
    } for r in rws]
    return {"type": "FeatureCollection", "features": feats}


tke = load_geojson("TKE.geojson", dummy_tke())
buffer_tke = load_geojson("Buffer_TKE.geojson", dummy_buffer_tke())
zona_banjir = load_geojson("Zona_Rawan_Banjir.geojson", dummy_zona_banjir())
blank_spot = load_geojson("Blank_Spot_Evakuasi.geojson", dummy_blank_spot())
populasi_rentan = load_geojson("Populasi_Rentan.geojson", dummy_populasi_rentan())


# ----------------------------------------------------------------------
# 2. BUAT PETA FOLIUM
# ----------------------------------------------------------------------
def buat_peta():
    m = folium.Map(location=[-6.145, 106.735], zoom_start=13, tiles="CartoDB positron")

    # a. Zona Rawan Banjir - poligon biru transparan
    folium.GeoJson(
        zona_banjir, name="Zona Rawan Banjir",
        style_function=lambda x: {"fillColor": "#3388ff", "color": "#3388ff", "weight": 1, "fillOpacity": 0.3},
        tooltip=folium.GeoJsonTooltip(fields=["nama"], aliases=["Zona:"]),
    ).add_to(m)

    # b. Buffer 1 KM TKE - poligon hijau transparan
    folium.GeoJson(
        buffer_tke, name="Buffer 1 KM TKE (Zona Aman Jalan Kaki)",
        style_function=lambda x: {"fillColor": "#2ecc71", "color": "#2ecc71", "weight": 1, "fillOpacity": 0.15},
    ).add_to(m)

    # c. Populasi Rentan - gradasi kuning ke merah berdasar total lansia+difabel
    def warna_rentan(total):
        if total >= 90:
            return "#b10026"
        elif total >= 60:
            return "#fc4e2a"
        elif total >= 30:
            return "#feb24c"
        return "#ffeda0"

    folium.GeoJson(
        populasi_rentan, name="Populasi Rentan (Lansia & Difabel)",
        style_function=lambda x: {
            "fillColor": warna_rentan(x["properties"]["total"]),
            "color": "#555555", "weight": 1, "fillOpacity": 0.6,
        },
        popup=folium.GeoJsonPopup(
            fields=["nama_rw", "lansia", "difabel", "status"],
            aliases=["Nama RW:", "Jumlah Lansia:", "Jumlah Difabel:", "Status:"],
        ),
    ).add_to(m)

    # d. Blank Spot Evakuasi - poligon merah (RW rawan banjir tanpa TKE)
    folium.GeoJson(
        blank_spot, name="Blank Spot Evakuasi (Sangat Penting!)",
        style_function=lambda x: {"fillColor": "#e31a1c", "color": "#e31a1c", "weight": 2, "fillOpacity": 0.5},
        popup=folium.GeoJsonPopup(
            fields=["nama_rw", "lansia", "difabel", "status"],
            aliases=["Nama RW:", "Jumlah Lansia:", "Jumlah Difabel:", "Status:"],
        ),
    ).add_to(m)

    # e. Titik Kumpul Evakuasi - titik hijau
    for f in tke["features"]:
        lon, lat = f["geometry"]["coordinates"]
        p = f["properties"]
        popup_html = f"<b>{p['nama']}</b><br>Tipe: {p['tipe']}<br>Kapasitas Maks: {p['kapasitas']} jiwa"
        folium.CircleMarker(
            location=[lat, lon], radius=8, color="#1a9850", fill=True,
            fill_color="#1a9850", fill_opacity=0.9,
            popup=folium.Popup(popup_html, max_width=250),
            tooltip=p["nama"],
        ).add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)

    # Legenda sederhana
    legend_html = """
    <div style="position: fixed; bottom: 30px; left: 30px; z-index: 9999;
                background: white; padding: 10px 14px; border: 1px solid #999;
                border-radius: 6px; font-size: 13px; line-height: 1.6;">
      <b>Legenda</b><br>
      <span style="color:#1a9850;">&#9679;</span> Titik Kumpul Evakuasi (TKE)<br>
      <span style="color:#2ecc71;">&#9632;</span> Buffer 1 KM TKE<br>
      <span style="color:#3388ff;">&#9632;</span> Zona Rawan Banjir<br>
      <span style="color:#e31a1c;">&#9632;</span> Blank Spot Evakuasi<br>
      <span style="color:#feb24c;">&#9632;</span> Populasi Rentan (kuning&rarr;merah)
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    return m


# ----------------------------------------------------------------------
# 3. TAMPILAN STREAMLIT
# ----------------------------------------------------------------------
st.title("Peta Keadilan Evakuasi Banjir DKI Jakarta")

col_peta, col_teks = st.columns([3, 1])

with col_peta:
    st_folium(buat_peta(), width=None, height=600, returned_objects=[])

with col_teks:
    st.subheader("Ringkasan Eksekutif")
    st.write(
        "Ditemukan 2 RW contoh di Jakarta Barat (sekitar DAS Kali Angke: "
        "Kapuk Muara dan Rawa Buaya) yang merupakan blank spot evakuasi "
        "(RW tanpa Titik Kumpul Evakuasi dalam radius aman) dengan total "
        "157 jiwa rentan (lansia dan difabel). Layer di peta dapat "
        "dinyalakan/dimatikan melalui panel kontrol di pojok kanan atas "
        "untuk fokus pada sebaran TKE atau zona rawan banjir. "
        "Ganti data contoh ini dengan hasil analisis QGIS Anda di folder "
        "`data/` (format GeoJSON) sebelum publikasi final."
    )
    st.caption("Skala mengikuti skala bawaan basemap CartoDB (lihat kontrol zoom di peta).")
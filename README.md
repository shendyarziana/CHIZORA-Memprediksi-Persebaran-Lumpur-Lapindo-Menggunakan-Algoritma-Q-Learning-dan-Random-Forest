# CHIZORA-Memprediksi-Persebaran-Lumpur-Lapindo-Menggunakan-Algoritma-Q-Learning-dan-Random-Forest

# CHIZORA — Geospatial Intelligence
**Satellite-Based Mudflow Distribution Monitoring & Prediction (Porong, Sidoarjo, Jawa Timur)**

Platform riset geospasial interaktif berbasis Python Streamlit untuk pemantauan dan prediksi distribusi lumpur Lapindo menggunakan fusi citra satelit **Sentinel-1 (SAR)** dan **Sentinel-2 (Multispektral)** serta algoritma **Random Forest** dan **Reinforcement Learning (Q-Learning)**.

## Struktur Repositori
```text
chizora_app/
├── app.py                        # Aplikasi utama Streamlit & antarmuka CHIZORA
├── research_core.py              # Kelas & fungsi asli penelitian (.ipynb) tanpa perubahan algoritma
├── styles.py                     # Sistem desain custom CSS (Earth-Tone: Deep Espresso, Bronze, Gold, Ivory)
├── requirements.txt              # Dependensi Python untuk Streamlit Community Cloud
├── packages.txt                  # Dependensi sistem GDAL/GEOS/PROJ untuk rasterio & geopandas
├── .streamlit/
│   └── config.toml               # Konfigurasi tema Streamlit
└── data/
    └── DATASET_ML_2015-2025.zip  # Dataset geospasial asli (AOI GeoJSON + citra Sentinel-1 & Sentinel-2)
```

## Cara Deploy ke GitHub & Streamlit Community Cloud
1. Ekstrak file ZIP ini dan unggah seluruh isi folder `chizora_app/` ke repositori GitHub Anda (pastikan `app.py`, `requirements.txt`, `packages.txt`, dan folder `data/` berada di root repositori).
2. Buka [share.streamlit.io](https://share.streamlit.io) dan hubungkan repositori GitHub Anda.
3. Pilih **Main file path**: `app.py`, lalu klik **Deploy**.

## NAMA TIM
1. DANIYS FAIZAH ATHAILLAH (25032014036)
LINK : https://github.com/daniysfaizah-sudo
2. NUR FAIZATUL LAILIYAH (25032014049)
LINK : https://github.com/lailyfaizah
3. MARDA AZZAH TAQIYYAH (25032014074)
LINK : https://github.com/mardazzh25
4. REYFANI NAZUWA PUTRI (25032014076)
LINK : https://github.com/melonchoco576-cpu
5. SHENDY ARZIANA CAHYANI (25032014079)
LINK : https://github.com/shendyarziana

# CHIZORA — Memprediksi Persebaran Lumpur Lapindo Menggunakan Algoritma Q-Learning dan Random Forest

**CHIZORA — Geospatial Intelligence**

*Satellite-Based Mudflow Distribution Monitoring & Prediction*  
Porong, Sidoarjo, Jawa Timur, Indonesia

---

## Tentang Proyek

**CHIZORA** merupakan platform riset geospasial interaktif berbasis Python dan Streamlit yang dikembangkan untuk melakukan pemantauan serta prediksi persebaran lumpur Lapindo di wilayah Porong, Sidoarjo, Jawa Timur.

Proyek ini memanfaatkan teknologi penginderaan jauh (*remote sensing*) dengan mengintegrasikan data citra satelit **Sentinel-1 (Synthetic Aperture Radar/SAR)** dan **Sentinel-2 (Multispectral)** untuk memperoleh informasi karakteristik wilayah terdampak.

Dalam proses analisis dan prediksi, CHIZORA menerapkan dua pendekatan algoritma, yaitu:

- **Q-Learning:** Algoritma Reinforcement Learning yang digunakan untuk pendekatan pembelajaran berbasis interaksi dan pengambilan keputusan.
- **Random Forest:** Algoritma Machine Learning berbasis kumpulan pohon keputusan yang digunakan untuk melakukan prediksi berdasarkan data dan variabel penelitian.

Hasil pengolahan data disajikan melalui antarmuka geospasial interaktif sehingga pengguna dapat mengamati hasil pemantauan dan prediksi persebaran lumpur secara lebih informatif.

## Teknologi yang Digunakan

| YANG DIGUNAKAN | Kegunaan |
|---|---|
| Python | Bahasa pemrograman utama |
| Streamlit | Pengembangan aplikasi web interaktif |
| Sentinel-1 | Data citra satelit radar (SAR) |
| Sentinel-2 | Data citra satelit multispektral |
| Random Forest | Algoritma prediksi Machine Learning |
| Q-Learning | Algoritma Reinforcement Learning |
| GeoPandas | Pengolahan data geospasial |
| Rasterio | Pengolahan data raster |
| NumPy & Pandas | Pengolahan dan analisis data |
| GDAL, GEOS & PROJ | Dukungan pemrosesan data geospasial |

## Struktur Repositori

```text
CHIZORA/
│
├── app.py
│   └── Aplikasi utama Streamlit dan antarmuka CHIZORA.
│
├── research_core.py
│   └── Kelas dan fungsi inti penelitian yang berasal
│       dari implementasi notebook penelitian.
│
├── styles.py
│   └── Sistem desain antarmuka menggunakan custom CSS
│       dengan tema Earth-Tone.
│
├── requirements.txt
│   └── Daftar dependensi Python.
│
├── packages.txt
│   └── Dependensi sistem untuk pemrosesan geospasial.
│
├── .streamlit/
│   └── config.toml
│       └── Konfigurasi tema aplikasi Streamlit.
│
└── data/
    └── DATASET_ML_2015-2025.zip
        └── Dataset penelitian geospasial yang mencakup
            AOI GeoJSON dan citra Sentinel-1 serta Sentinel-2.
```

## Fitur Utama

1. **Geospatial Monitoring**  
   Pemantauan wilayah terdampak lumpur Lapindo menggunakan data penginderaan jauh.

2. **Satellite Data Integration**  
   Integrasi data Sentinel-1 dan Sentinel-2 sebagai sumber informasi geospasial.

3. **Mudflow Distribution Prediction**  
   Prediksi persebaran lumpur menggunakan algoritma Q-Learning dan Random Forest.

4. **Interactive Dashboard**  
   Penyajian hasil analisis melalui dashboard berbasis Streamlit.

5. **Model Comparison**  
   Penyediaan dua pendekatan algoritma untuk mendukung analisis dan evaluasi hasil prediksi.

## Instalasi dan Menjalankan Aplikasi

### 1. Clone Repository

```bash
git clone https://github.com/USERNAME/CHIZORA.git
```

### 2. Masuk ke Direktori Proyek

```bash
cd CHIZORA
```

### 3. Buat Virtual Environment

```bash
python -m venv venv
```

Aktifkan virtual environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 4. Instal Dependensi

```bash
pip install -r requirements.txt
```

### 5. Jalankan Aplikasi

```bash
streamlit run app.py
```

Aplikasi akan berjalan melalui browser pada alamat lokal yang disediakan oleh Streamlit.

## Deployment

CHIZORA dapat dipublikasikan menggunakan **Streamlit Community Cloud** dengan menghubungkan repository GitHub.

Langkah deployment:

1. Pastikan seluruh file aplikasi sudah tersedia di repository GitHub.
2. Buka [Streamlit Community Cloud](https://share.streamlit.io/).
3. Hubungkan akun GitHub.
4. Pilih repository CHIZORA.
5. Atur *Main file path* menjadi `app.py`.
6. Klik **Deploy** untuk menjalankan aplikasi.

Pastikan dataset dan dependensi yang diperlukan tersedia serta sesuai dengan konfigurasi deployment.

## Tim Pengembang

Proyek ini dikembangkan oleh:

| No. | Nama | NIM | GitHub |
|---|---|---|---|
| 1 | DANIYS FAIZAH ATHAILLAH | 25032014036 | [@daniysfaizah-sudo](https://github.com/daniysfaizah-sudo) |
| 2 | NUR FAIZATUL LAILIYAH | 25032014049 | [@lailyfaizah](https://github.com/lailyfaizah) |
| 3 | MARDA AZZAH TAQIYYAH | 25032014074 | [@mardazzh25](https://github.com/mardazzh25) |
| 4 | REYFANI NAZUWA PUTRI | 25032014076 | [@melonchoco576-cpu](https://github.com/melonchoco576-cpu) |
| 5 | SHENDY ARZIANA CAHYANI | 25032014079 | [@shendyarziana](https://github.com/shendyarziana) |

## Tujuan Penelitian

Pengembangan CHIZORA bertujuan untuk mengeksplorasi pemanfaatan teknologi penginderaan jauh dan algoritma Machine Learning serta Reinforcement Learning dalam mendukung pemantauan dan prediksi persebaran lumpur Lapindo.

Melalui platform ini, hasil penelitian diharapkan dapat disajikan dalam bentuk visualisasi geospasial yang interaktif, informatif, dan mudah dipahami.

---

**CHIZORA — Geospatial Intelligence**  
*Satellite-Based Mudflow Distribution Monitoring & Prediction*

**Porong, Sidoarjo, Jawa Timur, Indonesia**

import os
import math
import zipfile
import random
import logging
import warnings
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.features import geometry_mask, shapes
from rasterio.warp import calculate_default_transform
from rasterio.vrt import WarpedVRT
from sklearn.ensemble import RandomForestRegressor
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape
from shapely.ops import unary_union
import folium

warnings.filterwarnings("ignore")
logging.getLogger("rasterio._env").setLevel(logging.ERROR)


def siapkan_folder_dataset(path_zip, folder_kerja="/tmp/dataset_lapindo"):
    """Mengekstrak dataset ZIP dan mendeteksi file AOI, folder Sentinel-1, dan Sentinel-2."""
    if not os.path.exists(folder_kerja) or not os.listdir(folder_kerja):
        os.makedirs(folder_kerja, exist_ok=True)
        with zipfile.ZipFile(path_zip, "r") as z:
            z.extractall(folder_kerja)

    file_aoi = ""
    folder_s1 = ""
    folder_s2 = ""

    for root, dirs, nama_files in os.walk(folder_kerja):
        for f in nama_files:
            if f.endswith(".geojson"):
                file_aoi = os.path.join(root, f)
            elif f.startswith("Sentinel1_"):
                folder_s1 = root
            elif f.startswith("Sentinel2_"):
                folder_s2 = root

    return file_aoi, folder_s1, folder_s2


class DatasetLapindo:
    """Kelas pengolahan citra Sentinel-1 dan Sentinel-2 (Persis dari kode penelitian .ipynb)."""

    def __init__(self, file_aoi, folder_s1, folder_s2):
        self.folder_s1 = folder_s1
        self.folder_s2 = folder_s2
        self.daftar_tahun = list(range(2015, 2026))

        aoi = gpd.read_file(file_aoi).to_crs("EPSG:32749")
        area_gabung = aoi.geometry.union_all()
        self.luas_aoi_ha = area_gabung.area / 10000.0

        citra_awal = os.path.join(folder_s2, "Sentinel2_Lapindo_2015.tif")
        with rasterio.open(citra_awal) as src:
            self.transform, self.lebar, self.tinggi = calculate_default_transform(
                src.crs, "EPSG:32749", src.width, src.height, *src.bounds, resolution=10
            )

        self.mask = geometry_mask(
            [area_gabung],
            out_shape=(self.tinggi, self.lebar),
            transform=self.transform,
            invert=True,
        )

    def ambil_citra(self, path_tif):
        with rasterio.open(path_tif) as src:
            nama_band = [str(b).upper() for b in src.descriptions]
            with WarpedVRT(
                src,
                crs="EPSG:32749",
                transform=self.transform,
                width=self.lebar,
                height=self.tinggi,
                nodata=-9999,
            ) as vrt:
                data = vrt.read().astype("float32")
        return data, nama_band

    def hitung_data_tahunan(self):
        baris = []
        for tahun in self.daftar_tahun:
            s1, band_s1 = self.ambil_citra(
                os.path.join(self.folder_s1, f"Sentinel1_Lapindo_{tahun}.tif")
            )
            b0 = s1[0][self.mask]
            b1 = s1[1][self.mask]
            ok_s1 = np.isfinite(b0) & (b0 != -9999) & np.isfinite(b1) & (b1 != -9999)

            rata_0 = float(np.mean(b0[ok_s1]))
            rata_1 = float(np.mean(b1[ok_s1]))

            if "VH" in band_s1 and "VV" in band_s1:
                rata_vh = rata_0 if band_s1.index("VH") == 0 else rata_1
                rata_vv = rata_1 if band_s1.index("VV") == 1 else rata_0
            else:
                rata_vv = max(rata_0, rata_1)
                rata_vh = min(rata_0, rata_1)

            s2, band_s2 = self.ambil_citra(
                os.path.join(self.folder_s2, f"Sentinel2_Lapindo_{tahun}.tif")
            )
            if "NDVI" in band_s2 and "NDWI" in band_s2:
                ndvi_raw = s2[band_s2.index("NDVI")][self.mask]
                ndwi_raw = s2[band_s2.index("NDWI")][self.mask]
                ok_s2 = (
                    np.isfinite(ndvi_raw)
                    & (ndvi_raw != -9999)
                    & np.isfinite(ndwi_raw)
                    & (ndwi_raw != -9999)
                )
                ndvi = ndvi_raw[ok_s2]
                ndwi = ndwi_raw[ok_s2]
            else:
                g = s2[0][self.mask]
                r = s2[1][self.mask]
                n = s2[2][self.mask]
                ok_s2 = (g > 0) & (r > 0) & (n > 0) & np.isfinite(n)
                g, r, n = g[ok_s2], r[ok_s2], n[ok_s2]
                ndvi = (n - r) / (n + r)
                ndwi = (g - n) / (g + n)

            lumpur = (ndvi < 0.1) & (ndwi > -0.05)
            persen = float(np.mean(lumpur))

            baris.append(
                {
                    "Tahun": tahun,
                    "Persen_Lumpur": persen,
                    "Luas_Lumpur_ha": persen * self.luas_aoi_ha,
                    "NDVI": float(np.mean(ndvi)),
                    "NDWI": float(np.mean(ndwi)),
                    "S1_VH": rata_vh,
                    "S1_VV": rata_vv,
                }
            )
        return pd.DataFrame(baris)

    def susun_pasangan_tahun(self, df):
        pasangan = []
        for i in range(len(df) - 1):
            t1 = df.loc[i]
            t2 = df.loc[i + 1]
            pasangan.append(
                {
                    "Tahun_Awal": int(t1["Tahun"]),
                    "Tahun_Target": int(t2["Tahun"]),
                    "Persen_Awal": t1["Persen_Lumpur"],
                    "NDVI": t1["NDVI"],
                    "NDWI": t1["NDWI"],
                    "S1_VH": t1["S1_VH"],
                    "S1_VV": t1["S1_VV"],
                    "Persen_Target": t2["Persen_Lumpur"],
                }
            )
        return pd.DataFrame(pasangan)


class QLearning:
    """Algoritma Reinforcement Learning (Q-Learning) persis dari kode penelitian .ipynb."""

    def __init__(self):
        self.state = [0, 1, 2, 3]
        self.action = [-1, 0, 1]
        self.step = 0.0
        self.alpha = 0.1
        self.gamma = 0.5
        self.epsilon = 0.2
        self.epoch = 300
        self.q_table = [[0.0 for _ in self.action] for _ in self.state]

    def get_state(self, persen):
        if persen < 0.50:
            return 0
        elif persen < 0.70:
            return 1
        elif persen < 0.75:
            return 2
        else:
            return 3

    def get_reward(self, p_awal, p_aktual, p_pred, aksi):
        selisih_aktual = p_aktual - p_awal
        if selisih_aktual > 0.015:
            arah_aktual = 1
        elif selisih_aktual < -0.015:
            arah_aktual = -1
        else:
            arah_aktual = 0

        skor_arah = 1.0 if aksi == arah_aktual else -1.0
        penalti_error = abs(p_pred - p_aktual)
        return skor_arah - penalti_error

    def latih(self, df_latih):
        random.seed(42)
        self.q_table = [[0.0 for _ in self.action] for _ in self.state]

        perubahan = [
            abs(r["Persen_Target"] - r["Persen_Awal"])
            for _, r in df_latih.iterrows()
            if r["Persen_Awal"] >= 0.50
        ]
        self.step = sum(perubahan) / len(perubahan) if len(perubahan) > 0 else 0.03

        for _ in range(self.epoch):
            for _, row in df_latih.iterrows():
                p_awal = row["Persen_Awal"]
                p_aktual = row["Persen_Target"]

                s = self.get_state(p_awal)
                s_next = self.get_state(p_aktual)
                if random.random() < self.epsilon:
                    a = random.choice(self.action)
                else:
                    nilai_q = self.q_table[s]
                    a = self.action[nilai_q.index(max(nilai_q))]

                idx_a = self.action.index(a)
                p_pred = min(1.0, max(0.0, p_awal + (a * self.step)))
                reward = self.get_reward(p_awal, p_aktual, p_pred, a)

                q_lama = self.q_table[s][idx_a]
                q_maks = max(self.q_table[s_next])
                self.q_table[s][idx_a] = q_lama + self.alpha * (
                    reward + self.gamma * q_maks - q_lama
                )

    def prediksi(self, persen_awal):
        s = self.get_state(persen_awal)
        nilai_q = self.q_table[s]
        a_optimal = self.action[nilai_q.index(max(nilai_q))]
        hasil = persen_awal + (a_optimal * self.step)
        return min(1.0, max(0.0, hasil))


class RandomForest:
    """Algoritma Random Forest Regressor persis dari kode penelitian .ipynb."""

    def __init__(self):
        self.fitur = ["Persen_Awal", "NDVI", "NDWI", "S1_VH", "S1_VV"]
        self.model = RandomForestRegressor(
            n_estimators=100, min_samples_leaf=2, random_state=42
        )

    def latih(self, df_latih):
        delta_target = df_latih["Persen_Target"] - df_latih["Persen_Awal"]
        self.model.fit(df_latih[self.fitur], delta_target)

    def prediksi(self, baris_uji):
        df_x = pd.DataFrame([baris_uji])[self.fitur]
        delta_pred = float(self.model.predict(df_x)[0])
        hasil = float(baris_uji["Persen_Awal"]) + delta_pred
        return min(1.0, max(0.0, hasil))


class Evaluasi:
    """Kelas perhitungan metrik evaluasi persis dari kode penelitian .ipynb."""

    def hitung_mae(self, y_asli, y_pred):
        return sum(abs(a - p) for a, p in zip(y_asli, y_pred)) / len(y_asli)

    def hitung_mse(self, y_asli, y_pred):
        return sum((a - p) ** 2 for a, p in zip(y_asli, y_pred)) / len(y_asli)

    def hitung_rmse(self, y_asli, y_pred):
        return math.sqrt(self.hitung_mse(y_asli, y_pred))

    def hitung_r2(self, y_asli, y_pred):
        rata_asli = sum(y_asli) / len(y_asli)
        ss_res = sum((a - p) ** 2 for a, p in zip(y_asli, y_pred))
        ss_tot = sum((a - rata_asli) ** 2 for a in y_asli)
        return 1.0 - (ss_res / ss_tot) if ss_tot != 0 else 0.0

    def hitung_recall_f1(self, y_awal, y_asli, y_pred):
        tp, fp, fn = 0, 0, 0
        for awal, asli, pred in zip(y_awal, y_asli, y_pred):
            label_asli = 1 if asli > awal else 0
            label_pred = 1 if pred > awal else 0
            if label_asli == 1 and label_pred == 1:
                tp += 1
            elif label_asli == 0 and label_pred == 1:
                fp += 1
            elif label_asli == 1 and label_pred == 0:
                fn += 1

        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        f1 = (
            (2 * precision * recall) / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )
        return recall, f1


def ekstrak_skor_spasial(dataset, folder_s2, file_aoi):
    """Menghitung skor prioritas perluasan spasial dari citra Sentinel-2 2025 (persis dari .ipynb)."""
    path_s2 = os.path.join(folder_s2, "Sentinel2_Lapindo_2025.tif")
    s2, band = dataset.ambil_citra(path_s2)

    if "NDVI" in band and "NDWI" in band:
        ndvi = s2[band.index("NDVI")]
        ndwi = s2[band.index("NDWI")]
    elif len(s2) == 3:
        hijau, merah, nir = s2[0], s2[1], s2[2]
        ndvi = (nir - merah) / (nir + merah + 1e-10)
        ndwi = (hijau - nir) / (hijau + nir + 1e-10)
    else:
        raise ValueError("Band NDVI dan NDWI tidak ditemukan.")

    valid = dataset.mask & np.isfinite(ndvi) & np.isfinite(ndwi)
    mask_2025 = valid & (ndvi < 0.1) & (ndwi > -0.05)

    jarak = (
        distance_transform_edt(~mask_2025)
        if mask_2025.any()
        else np.zeros(valid.shape)
    )

    skor = (1 - ndvi) + ndwi - jarak / (jarak.max() + 1e-10)
    skor[~valid] = -9999

    luas_piksel = abs(dataset.transform.a * dataset.transform.e) / 10000
    aoi = gpd.read_file(file_aoi).to_crs("EPSG:4326")
    pusat = aoi.geometry.union_all().centroid

    return {
        "valid": valid,
        "mask_2025": mask_2025,
        "skor": skor,
        "luas_piksel": luas_piksel,
        "aoi": aoi,
        "pusat": pusat,
    }


def ekstrak_mask_historis(dataset, folder_s2, tahun):
    """Mengekstrak mask lumpur aktual untuk tahun historis tertentu dari raster Sentinel-2 asli."""
    path_s2 = os.path.join(folder_s2, f"Sentinel2_Lapindo_{tahun}.tif")
    s2, band = dataset.ambil_citra(path_s2)

    if "NDVI" in band and "NDWI" in band:
        ndvi = s2[band.index("NDVI")]
        ndwi = s2[band.index("NDWI")]
    elif len(s2) == 3:
        hijau, merah, nir = s2[0], s2[1], s2[2]
        ndvi = (nir - merah) / (nir + merah + 1e-10)
        ndwi = (hijau - nir) / (hijau + nir + 1e-10)
    else:
        raise ValueError(f"Band NDVI dan NDWI tidak ditemukan untuk tahun {tahun}.")

    valid = dataset.mask & np.isfinite(ndvi) & np.isfinite(ndwi)
    return valid & (ndvi < 0.1) & (ndwi > -0.05)


def buat_prediksi_spasial(luas, valid, skor, luas_piksel):
    """Membentuk mask biner prediksi spasial (persis dari kode penelitian .ipynb)."""
    jumlah = min(int(luas / luas_piksel), valid.sum())
    hasil = np.zeros(valid.shape, dtype=bool)

    indeks = np.flatnonzero(valid)
    urutan = indeks[np.argsort(skor.ravel()[indeks])[::-1]]

    hasil.ravel()[urutan[:jumlah]] = True
    return hasil


def ubah_ke_peta(mask, transform):
    """Konversi raster mask menjadi GeoDataFrame EPSG:4326 (persis dari kode penelitian .ipynb)."""
    geometri = [
        shape(g)
        for g, nilai in shapes(
            mask.astype("uint8"), mask=mask, transform=transform
        )
        if nilai == 1
    ]

    if not geometri:
        return None

    hasil = gpd.GeoDataFrame(
        geometry=[unary_union(geometri)], crs="EPSG:32749"
    )

    return hasil.to_crs("EPSG:4326")


def buat_peta_folium(
    aoi,
    pusat,
    zona_utama,
    judul_utama,
    warna_utama,
    luas_utama,
    luas_2025,
    zona_sekunder=None,
    judul_sekunder=None,
    warna_sekunder="#9A7138",
    luas_sekunder=None,
    show_scale=True,
):
    """Membangun peta Folium interaktif dengan Esri World Imagery, batas AOI, geometri asli, dan LayerControl."""
    peta = folium.Map(
        location=[pusat.y, pusat.x],
        zoom_start=15,
        tiles=None,
        control_scale=show_scale,
    )

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Citra Satelit (Esri World Imagery)",
        overlay=False,
        control=True,
    ).add_to(peta)

    folium.GeoJson(
        aoi,
        name="Batas AOI Porong",
        style_function=lambda feature: {
            "fill": False,
            "color": "#E04F3E",
            "weight": 3.5,
            "dashArray": "6, 4",
        },
        tooltip="Batas Area of Interest (AOI) Lumpur Lapindo",
    ).add_to(peta)

    if zona_sekunder is not None and judul_sekunder is not None:
        folium.GeoJson(
            zona_sekunder,
            name=judul_sekunder,
            style_function=lambda feature: {
                "fillColor": warna_sekunder,
                "color": "#6E4E23",
                "weight": 1.5,
                "fillOpacity": 0.48,
            },
            tooltip=f"{judul_sekunder}: {luas_sekunder:.2f} ha",
        ).add_to(peta)

    if zona_utama is not None:
        folium.GeoJson(
            zona_utama,
            name=judul_utama,
            style_function=lambda feature: {
                "fillColor": warna_utama,
                "color": "#38291F",
                "weight": 2.0,
                "fillOpacity": 0.65,
            },
            tooltip=f"{judul_utama}: {luas_utama:.2f} ha",
        ).add_to(peta)

    # Legenda terintegrasi bernuansa Ivory & Bronze
    baris_sekunder = ""
    if zona_sekunder is not None and judul_sekunder is not None:
        baris_sekunder = f"""
        <div style="display:flex;align-items:center;gap:8px;margin-top:6px;">
            <span style="display:inline-block;width:13px;height:13px;background:{warna_sekunder};border:1px solid #493527;border-radius:3px;"></span>
            <span style="font-size:12px;color:#493527;">{judul_sekunder} ({luas_sekunder:.2f} ha)</span>
        </div>
        """

    legenda = f"""
    <div style="
        position:fixed;
        bottom:24px;
        left:24px;
        width:280px;
        background:rgba(255, 252, 246, 0.92);
        backdrop-filter:blur(8px);
        border:1.5px solid #9A7138;
        border-radius:12px;
        box-shadow:0 8px 24px rgba(56, 41, 31, 0.22);
        z-index:9999;
        padding:14px 16px;
        font-family:'Plus Jakarta Sans', sans-serif;
        color:#38291F;
    ">
        <div style="font-size:10px;letter-spacing:1.6px;font-weight:700;color:#9A7138;text-transform:uppercase;">
            CHIZORA SPATIAL LAYER
        </div>
        <div style="font-size:15px;font-weight:800;color:#38291F;margin-top:2px;line-height:1.25;">
            {judul_utama.upper()}
        </div>
        <hr style="border:none;border-top:1px solid rgba(154,113,56,0.35);margin:9px 0;">
        <div style="display:flex;align-items:center;gap:8px;">
            <span style="display:inline-block;width:13px;height:13px;background:{warna_utama};border:1px solid #38291F;border-radius:3px;"></span>
            <span style="font-size:12.5px;font-weight:600;color:#38291F;">{judul_utama}</span>
        </div>
        {baris_sekunder}
        <div style="display:flex;align-items:center;gap:8px;margin-top:6px;">
            <span style="display:inline-block;width:14px;height:0;border-top:2.5px dashed #E04F3E;"></span>
            <span style="font-size:12px;color:#493527;">Batas AOI Penelitian</span>
        </div>
        <div style="background:#F5F1E8;border:1px solid rgba(154,113,56,0.3);border-radius:8px;padding:8px 10px;margin-top:10px;">
            <div style="display:flex;justify-content:space-between;font-size:11.5px;margin-bottom:4px;">
                <span style="color:#6E5644;">Luas Layer Aktif:</span>
                <strong style="color:#38291F;">{luas_utama:.2f} ha</strong>
            </div>
            <div style="display:flex;justify-content:space-between;font-size:11.5px;">
                <span style="color:#6E5644;">Baseline 2025:</span>
                <strong style="color:#9A7138;">{luas_2025:.2f} ha</strong>
            </div>
        </div>
        <div style="font-size:10px;color:#7D6452;margin-top:8px;text-align:right;font-family:monospace;">
            7°31'36"S 112°42'51"E • EPSG:4326
        </div>
    </div>
    """

    peta.get_root().html.add_child(folium.Element(legenda))
    folium.LayerControl(collapsed=False).add_to(peta)

    batas = aoi.total_bounds
    peta.fit_bounds([[batas[1], batas[0]], [batas[3], batas[2]]])

    return peta

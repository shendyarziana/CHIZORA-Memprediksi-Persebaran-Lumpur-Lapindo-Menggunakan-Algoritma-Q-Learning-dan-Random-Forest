import logging
import math
import os
import random
import zipfile

import folium
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask, shapes
from rasterio.warp import calculate_default_transform
from rasterio.vrt import WarpedVRT
from scipy.ndimage import distance_transform_edt
from shapely.geometry import shape
from shapely.ops import unary_union
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import f1_score, mean_absolute_error, mean_squared_error, r2_score, recall_score

logging.getLogger("rasterio._env").setLevel(logging.ERROR)


def siapkan_folder_dataset(path_zip, folder_kerja=".cache_dataset"):
    os.makedirs(folder_kerja, exist_ok=True)
    with zipfile.ZipFile(path_zip, "r") as zf:
        zf.extractall(folder_kerja)

    file_aoi = ""
    folder_s1 = ""
    folder_s2 = ""

    for root, _, files in os.walk(folder_kerja):
        if "__MACOSX" in root:
            continue
        for f in files:
            if f.endswith(".geojson") and not file_aoi:
                file_aoi = os.path.join(root, f)
            elif (f.startswith("Sentinel1_") or f.startswith("S1_")) and f.endswith(".tif") and not folder_s1:
                folder_s1 = root
            elif (f.startswith("Sentinel2_") or f.startswith("S2_")) and f.endswith(".tif") and not folder_s2:
                folder_s2 = root

    if not (file_aoi and folder_s1 and folder_s2):
        raise FileNotFoundError("Struktur AOI atau raster Sentinel-1/2 di dalam ZIP tidak lengkap.")

    return file_aoi, folder_s1, folder_s2


def _cari_file_raster(folder, prefix_list, tahun):
    kandidat_nama = []
    for pref in prefix_list:
        kandidat_nama.append(f"{pref}Lapindo_{tahun}.tif")
        kandidat_nama.append(f"{pref}{tahun}.tif")

    for nama in kandidat_nama:
        kandidat = os.path.join(folder, nama)
        if os.path.exists(kandidat):
            return kandidat
    raise FileNotFoundError(f"Raster tahun {tahun} tidak ditemukan di {folder}")


class DatasetLapindo:

    def __init__(self, path_aoi, folder_s1, folder_s2, daftar_tahun=None):
        self.path_aoi = path_aoi
        self.folder_s1 = folder_s1
        self.folder_s2 = folder_s2

        gdf = gpd.read_file(path_aoi)
        if gdf.crs is None:
            gdf = gdf.set_crs(epsg=4326)
        self.aoi_wgs84 = gdf.to_crs("EPSG:4326")
        self.aoi_utm = gdf.to_crs("EPSG:32749")

        area_gabung = self.aoi_utm.geometry.union_all()
        self.luas_aoi_ha = float(area_gabung.area / 10000.0)

        if daftar_tahun is not None:
            self.daftar_tahun = list(daftar_tahun)
        else:
            tahun_s2 = []
            for f in os.listdir(folder_s2):
                if (f.startswith("Sentinel2_") or f.startswith("S2_")) and f.endswith(".tif"):
                    bagian = os.path.splitext(f)[0].split("_")[-1]
                    if bagian.isdigit():
                        tahun_s2.append(int(bagian))
            self.daftar_tahun = sorted(list(set(tahun_s2))) if tahun_s2 else list(range(2015, 2026))

        ref_tif = _cari_file_raster(folder_s2, ["Sentinel2_", "S2_"], self.daftar_tahun[0])
        with rasterio.open(ref_tif) as src:
            self.transform, self.lebar, self.tinggi = calculate_default_transform(
                src.crs,
                "EPSG:32749",
                src.width,
                src.height,
                *src.bounds,
                resolution=10,
            )

        self.crs = "EPSG:32749"
        self.shape = (self.tinggi, self.lebar)
        self.luas_piksel_ha = float((abs(self.transform.a) * abs(self.transform.e)) / 10000.0)

        self.mask = geometry_mask(
            [area_gabung],
            out_shape=(self.tinggi, self.lebar),
            transform=self.transform,
            invert=True,
        )
        self.valid_aoi = self.mask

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

    def _ekstrak_ndvi_ndwi(self, s2, band_s2):
        if "NDVI" in band_s2 and "NDWI" in band_s2:
            ndvi_raw = s2[band_s2.index("NDVI")][self.mask]
            ndwi_raw = s2[band_s2.index("NDWI")][self.mask]
            ok_s2 = (
                np.isfinite(ndvi_raw)
                & (ndvi_raw != -9999)
                & np.isfinite(ndwi_raw)
                & (ndwi_raw != -9999)
            )
            return ndvi_raw[ok_s2], ndwi_raw[ok_s2]

        if len(s2) >= 3:
            g = s2[0][self.mask]
            r = s2[1][self.mask]
            n = s2[2][self.mask]
            ok_s2 = (g > 0) & (r > 0) & (n > 0) & np.isfinite(n)
            g, r, n = g[ok_s2], r[ok_s2], n[ok_s2]
            ndvi = (n - r) / (n + r)
            ndwi = (g - n) / (g + n)
            return ndvi, ndwi

        raise ValueError("Band NDVI/NDWI maupun band RGB/NIR tidak ditemukan.")

    def hitung_data_tahunan(self):
        rekaman = []
        for th in self.daftar_tahun:
            p_s1 = _cari_file_raster(self.folder_s1, ["Sentinel1_", "S1_"], th)
            p_s2 = _cari_file_raster(self.folder_s2, ["Sentinel2_", "S2_"], th)

            s1, band_s1 = self.ambil_citra(p_s1)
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

            s2, band_s2 = self.ambil_citra(p_s2)
            ndvi, ndwi = self._ekstrak_ndvi_ndwi(s2, band_s2)

            lumpur = (ndvi < 0.1) & (ndwi > -0.05)
            persen = float(np.mean(lumpur))

            rekaman.append(
                {
                    "Tahun": int(th),
                    "Persen_Lumpur": persen,
                    "Luas_Lumpur_ha": persen * self.luas_aoi_ha,
                    "NDVI": float(np.mean(ndvi)),
                    "NDWI": float(np.mean(ndwi)),
                    "S1_VH": rata_vh,
                    "S1_VV": rata_vv,
                }
            )

        return pd.DataFrame(rekaman).sort_values("Tahun").reset_index(drop=True)

    def susun_pasangan_tahun(self, df):
        pasangan = []
        for i in range(len(df) - 1):
            t1 = df.loc[i]
            t2 = df.loc[i + 1]
            delta_lalu = (
                float(t1["Persen_Lumpur"] - df.loc[i - 1, "Persen_Lumpur"])
                if i > 0
                else 0.0
            )
            pasangan.append(
                {
                    "Tahun_Awal": int(t1["Tahun"]),
                    "Tahun_Target": int(t2["Tahun"]),
                    "Persen_Awal": float(t1["Persen_Lumpur"]),
                    "Delta_Lalu": delta_lalu,
                    "NDVI": float(t1["NDVI"]),
                    "NDWI": float(t1["NDWI"]),
                    "S1_VH": float(t1["S1_VH"]),
                    "S1_VV": float(t1["S1_VV"]),
                    "Persen_Target": float(t2["Persen_Lumpur"]),
                }
            )
        return pd.DataFrame(pasangan)


class QLearning:

    def __init__(self):
        self.state = [0, 1, 2, 3]
        self.action = [-1, 0, 1]
        self.step = 0.03
        self.alpha = 0.1
        self.gamma = 0.9
        self.epsilon_awal = 1.0
        self.epsilon_akhir = 0.05
        self.epoch = 500
        self.q_table = [[0.0 for _ in self.action] for _ in self.state]

    def get_state(self, persen):
        if persen < 0.55:
            return 0
        elif persen < 0.70:
            return 1
        elif persen < 0.75:
            return 2
        else:
            return 3

    def step_lingkungan(self, p_awal, aksi, p_aktual):
        p_pred = min(1.0, max(0.0, p_awal + (aksi * self.step)))
        s_next = self.get_state(p_pred)
        reward = -abs(p_pred - p_aktual) * 100.0
        return p_pred, s_next, reward

    def latih(self, df_latih):
        random.seed(42)
        self.q_table = [[0.0 for _ in self.action] for _ in self.state]

        perubahan = sorted(
            [abs(float(r["Persen_Target"] - r["Persen_Awal"])) for _, r in df_latih.iterrows()]
        )
        n = len(perubahan)
        self.step = perubahan[n // 2] if n > 0 else 0.03

        for ep in range(self.epoch):
            rasio = ep / self.epoch
            epsilon = self.epsilon_awal - rasio * (self.epsilon_awal - self.epsilon_akhir)

            for i in range(len(df_latih)):
                row = df_latih.iloc[i]
                p_awal = float(row["Persen_Awal"])
                p_aktual = float(row["Persen_Target"])
                terminal = i == len(df_latih) - 1

                s = self.get_state(p_awal)
                if random.random() < epsilon:
                    a = random.choice(self.action)
                else:
                    nilai_q = self.q_table[s]
                    a = self.action[nilai_q.index(max(nilai_q))]

                idx_a = self.action.index(a)
                _, s_next, reward = self.step_lingkungan(p_awal, a, p_aktual)

                q_lama = self.q_table[s][idx_a]
                target_bellman = (
                    reward
                    if terminal
                    else (reward + self.gamma * max(self.q_table[s_next]))
                )
                self.q_table[s][idx_a] = q_lama + self.alpha * (target_bellman - q_lama)

    def prediksi(self, persen_awal):
        s = self.get_state(float(persen_awal))
        nilai_q = self.q_table[s]
        a_optimal = self.action[nilai_q.index(max(nilai_q))]
        hasil = float(persen_awal) + (a_optimal * self.step)
        return float(min(1.0, max(0.0, hasil)))


class RandomForest:

    def __init__(self):
        self.fitur = [
            "Persen_Awal",
            "Delta_Lalu",
            "NDVI",
            "NDWI",
            "S1_VH",
            "S1_VV",
        ]
        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=3,
            min_samples_leaf=2,
            random_state=42,
        )

    def latih(self, df_latih):
        delta_target = df_latih["Persen_Target"] - df_latih["Persen_Awal"]
        self.model.fit(df_latih[self.fitur], delta_target)

    def prediksi(self, baris_uji):
        df_x = pd.DataFrame([baris_uji])[self.fitur]
        delta_pred = float(self.model.predict(df_x)[0])
        hasil = float(baris_uji["Persen_Awal"]) + delta_pred
        return float(min(1.0, max(0.0, hasil)))


class Evaluasi:

    def hitung_mse(self, y_asli, y_pred):
        return float(mean_squared_error(y_asli, y_pred))

    def hitung_mae(self, y_asli, y_pred):
        return float(mean_absolute_error(y_asli, y_pred))

    def hitung_rmse(self, y_asli, y_pred):
        return float(math.sqrt(self.hitung_mse(y_asli, y_pred)))

    def hitung_r2(self, y_asli, y_pred):
        return float(r2_score(y_asli, y_pred))

    def hitung_recall_f1(self, y_awal, y_asli, y_pred):
        y_awal = np.asarray(y_awal, dtype=float)
        y_asli = np.asarray(y_asli, dtype=float)
        y_pred = np.asarray(y_pred, dtype=float)
        arah_asli = (y_asli - y_awal) > 0
        arah_pred = (y_pred - y_awal) > 0
        rec = float(recall_score(arah_asli, arah_pred, zero_division=0))
        f1 = float(f1_score(arah_asli, arah_pred, zero_division=0))
        return rec, f1


def _ambil_ndvi_ndwi_grid(dataset, folder_s2, tahun):
    p_s2 = _cari_file_raster(folder_s2, ["Sentinel2_", "S2_"], int(tahun))
    s2, band = dataset.ambil_citra(p_s2)

    if "NDVI" in band and "NDWI" in band:
        ndvi = s2[band.index("NDVI")]
        ndwi = s2[band.index("NDWI")]
    elif len(s2) >= 3:
        hijau, merah, nir = s2[0], s2[1], s2[2]
        ndvi = (nir - merah) / (nir + merah + 1e-10)
        ndwi = (hijau - nir) / (hijau + nir + 1e-10)
    else:
        raise ValueError("Band NDVI dan NDWI tidak ditemukan.")

    valid = dataset.mask & np.isfinite(ndvi) & np.isfinite(ndwi) & (ndvi != -9999) & (ndwi != -9999)
    return ndvi, ndwi, valid


def ekstrak_skor_spasial(dataset, folder_s2, file_aoi, tahun=None):
    tahun_acuan = int(tahun) if tahun is not None else int(dataset.daftar_tahun[-1])
    ndvi, ndwi, valid = _ambil_ndvi_ndwi_grid(dataset, folder_s2, tahun_acuan)

    mask_acuan = valid & (ndvi < 0.1) & (ndwi > -0.05)
    jarak = distance_transform_edt(~mask_acuan) if mask_acuan.any() else np.zeros(valid.shape, dtype=np.float32)

    skor = (1.0 - ndvi) + ndwi - jarak / (float(jarak.max()) + 1e-10)
    skor = np.where(valid, skor, -9999.0).astype(np.float32)

    aoi_wgs = gpd.read_file(file_aoi)
    if aoi_wgs.crs is None:
        aoi_wgs = aoi_wgs.set_crs(epsg=4326)
    aoi_wgs = aoi_wgs.to_crs("EPSG:4326")
    pusat = aoi_wgs.geometry.union_all().centroid

    return {
        "aoi": aoi_wgs,
        "pusat": pusat,
        "valid": valid,
        "skor": skor,
        "luas_piksel": dataset.luas_piksel_ha,
    }


def ekstrak_mask_historis(dataset, folder_s2, tahun):
    ndvi, ndwi, valid = _ambil_ndvi_ndwi_grid(dataset, folder_s2, tahun)
    return valid & (ndvi < 0.1) & (ndwi > -0.05)


def buat_prediksi_spasial(luas, valid, skor, luas_piksel):
    jumlah = min(int(round(luas / luas_piksel)), int(valid.sum()))
    hasil = np.zeros(valid.shape, dtype=bool)
    indeks = np.flatnonzero(valid)
    urutan = indeks[np.argsort(skor.ravel()[indeks])[::-1]]
    hasil.ravel()[urutan[:jumlah]] = True
    return hasil


def ubah_ke_peta(mask, transform, crs_asal="EPSG:32749"):
    geometri = [
        shape(g)
        for g, nilai in shapes(
            mask.astype("uint8"),
            mask=mask,
            transform=transform,
        )
        if nilai == 1
    ]
    if not geometri:
        return None

    hasil = gpd.GeoDataFrame(
        geometry=[unary_union(geometri)],
        crs=crs_asal,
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
    nama_file=None,
):
    peta = folium.Map(
        location=[pusat.y, pusat.x],
        zoom_start=15,
        tiles=None,
    )

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Citra Satelit",
        overlay=False,
        control=True,
    ).add_to(peta)

    folium.GeoJson(
        aoi,
        name="Batas AOI",
        style_function=lambda feature: {
            "fill": False,
            "color": "red",
            "weight": 4,
        },
    ).add_to(peta)

    if zona_utama is not None and len(zona_utama) > 0:
        folium.GeoJson(
            zona_utama,
            name=judul_utama,
            style_function=lambda feature: {
                "fillColor": warna_utama,
                "color": "red",
                "weight": 2,
                "fillOpacity": 0.65,
            },
            tooltip=f"{judul_utama}: {luas_utama:.2f} ha",
        ).add_to(peta)

    legenda = f"""
    <div style="
        position:fixed;
        bottom:30px;
        left:30px;
        width:280px;
        background:white;
        border:2px solid grey;
        z-index:9999;
        padding:15px;
        font-size:15px;
    ">
        <b style="font-size:18px;">{judul_utama.upper()}</b>
        <hr>
        <span style="color:{warna_utama};">&#9632;</span> Zona Prediksi<br><br>
        <b>Luas Prediksi 2026:</b><br>{luas_utama:.2f} ha<br><br>
        <b>Luas Lumpur 2025:</b><br>{luas_2025:.2f} ha<br><br>
        <span style="color:red;">&#9473;&#9473;</span> Batas AOI
    </div>
    """

    peta.get_root().html.add_child(folium.Element(legenda))
    folium.LayerControl().add_to(peta)

    batas = aoi.total_bounds
    peta.fit_bounds([
        [batas[1], batas[0]],
        [batas[3], batas[2]],
    ])

    if nama_file:
        peta.save(nama_file)

    return peta

"""Grades mensais do Xavier (BR-DWGD v3.2.4) -> BHC por pixel -> séries municipais.

Etapas
1. Lê Tmax, Tmin, pr e ETo mensais de 1991-2020.
   - Tmed = (Tmax + Tmin) / 2 (°C)
   - P: total mensal (mm/mês)
   - ETP = ETo Penman-Monteith (mm/dia, média do mês) x nº de dias do mês (mm/mês)
2. Balanço Hídrico Climatológico de Thornthwaite & Mather (1955), CAD = 100 mm, pixel a pixel,
   com `agrometeorologiapy.balanco_hidrico_climatologico_grade` (armazenamento cíclico):
   - BHC normal: sobre a normal mensal 1991-2020 de P e ETP;
   - BHC anual: aplicado a cada ano (série para as tendências).
3. Média municipal ponderada pela fração do pixel dentro do polígono (exactextract).
   Municípios sem pixel válido (ilhas oceânicas) recebem o pixel válido mais próximo do centroide.

Saídas em dados/processados/:
  municipios_mensal.parquet  codigo_ibge, ano, mes, Tmed, pr, etp, deficit, etr, exc
  municipios_normal_bhc.parquet  codigo_ibge, mes, Tmed, pr, etp, deficit, etr, exc  (BHC da normal)
"""
import calendar
import tempfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import xarray as xr
from agrometeorologiapy import balanco_hidrico_climatologico_grade
from exactextract import exact_extract
from rasterio.transform import from_origin

from config import ANO_FIM, ANO_INI, CAD, DIR_LIMITES, DIR_PROC, DIR_XAVIER

LAGOAS = {"4300001", "4300002"}  # Lagoa Mirim e Lagoa dos Patos (não são municípios)


def ler(var):
    arq = next(DIR_XAVIER.glob(f"{var}_*_BR-DWGD_monthly_*.nc"))
    da = xr.open_dataset(arq)[var].sel(time=slice(f"{ANO_INI}", f"{ANO_FIM}"))
    da = da.sortby("latitude", ascending=False)  # norte -> sul, como em um GeoTIFF
    return da.astype("float32").load()


def matriz_pesos(mun, shape, transform, valido, tmpdir):
    """Matriz esparsa (n_mun x n_pixels) com a fração de cobertura de cada pixel em cada município,
    normalizada sobre os pixels válidos (exactextract, calculada uma única vez)."""
    from scipy import sparse
    h, w = shape
    caminho = Path(tmpdir) / "grade.tif"
    with rasterio.open(caminho, "w", driver="GTiff", height=h, width=w, count=1, dtype="float32",
                       crs="EPSG:4326", transform=transform) as dst:
        dst.write(np.zeros((1, h, w), dtype="float32"))
    df = exact_extract(str(caminho), mun, ["cell_id", "coverage"], include_cols=["codigo_ibge"], output="pandas")
    df = df.set_index("codigo_ibge").loc[mun["codigo_ibge"]]
    linhas, cols, vals = [], [], []
    for k, (cid, cov) in enumerate(zip(df["cell_id"], df["coverage"])):
        cid = np.asarray(cid, dtype=np.int64); cov = np.asarray(cov, dtype=float)
        ok = valido.ravel()[cid] & (cov > 0)
        linhas.append(np.full(ok.sum(), k)); cols.append(cid[ok]); vals.append(cov[ok])
    W = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(linhas), np.concatenate(cols))),
                          shape=(len(mun), h * w))
    soma = np.asarray(W.sum(axis=1)).ravel()
    W = sparse.diags(np.where(soma > 0, 1 / np.where(soma > 0, soma, 1), 0)) @ W
    return W.tocsr(), soma > 0


def zonal(arr, W, tem_pixel):
    """Média ponderada por cobertura de cada banda em cada município -> array (n_mun, n_bandas)."""
    n = arr.shape[0]
    X = np.nan_to_num(arr.reshape(n, -1).T.astype("float64"))  # pixels x bandas
    out = W @ X
    out[~tem_pixel] = np.nan
    return out


def preenche_vazios(vals, arr, lat, lon, mun):
    """Municípios sem pixel válido: usa o pixel válido mais próximo do ponto interior."""
    vazios = np.where(np.isnan(vals).all(axis=1))[0]
    if len(vazios) == 0:
        return vals
    arr = np.asarray(arr)
    ii, jj = np.where(~np.isnan(arr[0]))
    cent = mun.geometry.iloc[vazios].representative_point()
    for k, pt in zip(vazios, cent):
        m = np.argmin((lat[ii] - pt.y) ** 2 + (lon[jj] - pt.x) ** 2)
        vals[k] = arr[:, ii[m], jj[m]]
    print(f"    {len(vazios)} municípios sem pixel interno -> pixel mais próximo: "
          f"{mun['nome_municipio'].iloc[vazios].tolist()}")
    return vals


def main():
    print("Lendo grades do Xavier...")
    tmax, tmin, pr, eto = (ler(v) for v in ["Tmax", "Tmin", "pr", "ETo"])
    tempo = pd.DatetimeIndex(pr.time.values)
    anos, meses = tempo.year.to_numpy(), tempo.month.to_numpy()
    assert len(tempo) == 12 * (ANO_FIM - ANO_INI + 1)
    dias = np.array([calendar.monthrange(a, m)[1] for a, m in zip(anos, meses)], dtype="float32")

    lat, lon = pr.latitude.values, pr.longitude.values
    res = float(abs(lon[1] - lon[0]))
    transform = from_origin(lon.min() - res / 2, lat.max() + res / 2, res, res)

    Tmed = ((tmax.values + tmin.values) / 2).astype("float32")
    P = pr.values
    ETP = (eto.values * dias[:, None, None]).astype("float32")
    print(f"  grade {P.shape}, período {tempo[0]:%Y-%m} a {tempo[-1]:%Y-%m}")

    # --- BHC anual (um ciclo de 12 meses por ano) ---
    print("BHC anual (Thornthwaite-Mather, CAD = 100 mm)...")
    DEF = np.full_like(P, np.nan); ETR = np.full_like(P, np.nan); EXC = np.full_like(P, np.nan)
    for a in np.unique(anos):
        s = anos == a
        bh = balanco_hidrico_climatologico_grade(P[s], ETP[s], CAD=CAD, ciclico=True)
        DEF[s], ETR[s], EXC[s] = bh["DEF"], bh["ETR"], bh["EXC"]

    # --- BHC da normal 1991-2020 ---
    print("BHC da normal climatológica...")
    import warnings
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    Pn = np.stack([np.nanmean(P[meses == m], axis=0) for m in range(1, 13)])
    ETPn = np.stack([np.nanmean(ETP[meses == m], axis=0) for m in range(1, 13)])
    Tn = np.stack([np.nanmean(Tmed[meses == m], axis=0) for m in range(1, 13)])
    bhn = balanco_hidrico_climatologico_grade(Pn, ETPn, CAD=CAD, ciclico=True)

    # verificação de fechamento do balanço: P = ETR + EXC + ΔARM (no ciclo anual ΔARM = 0)
    fech = np.nanmax(np.abs(Pn.sum(0) - bhn["ETR"].sum(0) - bhn["EXC"].sum(0)))
    print(f"  fechamento do BHC normal (máx |P - ETR - EXC| anual): {fech:.3f} mm")

    # --- Médias municipais ---
    mun = gpd.read_file(DIR_LIMITES / "municipios.gpkg")
    mun["codigo_ibge"] = mun["codigo_ibge"].astype(str)
    mun = mun[~mun["codigo_ibge"].isin(LAGOAS)].reset_index(drop=True)
    mun["geometry"] = mun.geometry.simplify(0.001)
    print(f"Estatística zonal para {len(mun)} municípios...")

    valido = ~np.isnan(P).any(axis=0)
    with tempfile.TemporaryDirectory() as tmp:
        W, tem_pixel = matriz_pesos(mun, valido.shape, transform, valido, tmp)
    print(f"  municípios sem pixel válido: {(~tem_pixel).sum()}")
    saida_m, saida_n = {}, {}
    for nome, arr in [("Tmed", Tmed), ("pr", P), ("etp", ETP), ("deficit", DEF), ("etr", ETR), ("exc", EXC)]:
        saida_m[nome] = preenche_vazios(zonal(arr, W, tem_pixel), arr, lat, lon, mun)
    for nome, arr in [("Tmed", Tn), ("pr", Pn), ("etp", ETPn), ("deficit", bhn["DEF"]),
                      ("etr", bhn["ETR"]), ("exc", bhn["EXC"])]:
        saida_n[nome] = preenche_vazios(zonal(arr, W, tem_pixel), arr, lat, lon, mun)

    n_mun, n_t = len(mun), len(tempo)
    mensal = pd.DataFrame({
        "codigo_ibge": np.repeat(mun["codigo_ibge"].to_numpy(), n_t),
        "ano": np.tile(anos, n_mun),
        "mes": np.tile(meses, n_mun),
        **{k: v.reshape(-1) for k, v in saida_m.items()},
    })
    normal = pd.DataFrame({
        "codigo_ibge": np.repeat(mun["codigo_ibge"].to_numpy(), 12),
        "mes": np.tile(np.arange(1, 13), n_mun),
        **{k: v.reshape(-1) for k, v in saida_n.items()},
    })
    print(f"NaN remanescentes (mensal): {mensal.isna().sum().to_dict()}")
    mensal.to_parquet(DIR_PROC / "municipios_mensal.parquet", index=False)
    normal.to_parquet(DIR_PROC / "municipios_normal_bhc.parquet", index=False)

    # centroides (para mapas de pontos)
    cen = mun.to_crs("EPSG:5880").representative_point().to_crs("EPSG:4326")
    pd.DataFrame({"codigo_ibge": mun["codigo_ibge"], "nome_municipio": mun["nome_municipio"],
                  "uf_sigla": mun["uf_sigla"], "longitude": cen.x, "latitude": cen.y}).to_csv(
        DIR_PROC / "municipios_centroides.csv", index=False)
    print("Arquivos gravados em dados/processados/.")


if __name__ == "__main__":
    main()

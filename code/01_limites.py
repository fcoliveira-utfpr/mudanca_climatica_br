"""Baixa limites territoriais e tabelas de bioma do IBGE.

Saídas em dados/limites/:
  municipios.gpkg, ufs.gpkg, biomas.gpkg, paises_am_sul.gpkg
  bioma_municipio.csv  (codigo_ibge, nome_municipio, uf_sigla, bioma, interbioma)
"""
import io

import geobr
import geopandas as gpd
import pandas as pd
import requests

from config import DIR_LIMITES, UF_POR_CODIGO

URL_PRED = ("https://geoftp.ibge.gov.br/informacoes_ambientais/estudos_ambientais/"
            "biomas/documentos/Bioma_Predominante_por_Municipio_2024.csv")
URL_LISTA = ("https://geoftp.ibge.gov.br/informacoes_ambientais/estudos_ambientais/"
             "biomas/documentos/Lista_Municipio_Bioma_250mil.xls")


def baixar(url):
    r = requests.get(url, timeout=120)
    r.raise_for_status()
    return r.content


def com_retentativa(func, n=5):
    """Repete a chamada (sem argumentos: o geobr resolve `year` inspecionando a pilha)."""
    import time
    for i in range(n):
        try:
            return func()
        except Exception as e:  # servidores do geobr oscilam
            print(f"  tentativa {i + 1} falhou ({type(e).__name__}); repetindo...")
            time.sleep(5)
    raise RuntimeError("falha no download via geobr")


REGIAO = {**{s: "Norte" for s in ["RO", "AC", "AM", "RR", "PA", "AP", "TO"]},
          **{s: "Nordeste" for s in ["MA", "PI", "CE", "RN", "PB", "PE", "AL", "SE", "BA"]},
          **{s: "Sudeste" for s in ["MG", "ES", "RJ", "SP"]},
          **{s: "Sul" for s in ["PR", "SC", "RS"]},
          **{s: "Centro-Oeste" for s in ["MS", "MT", "GO", "DF"]}}


def main():
    # Malhas
    arq_mun = DIR_LIMITES / "municipios.gpkg"
    if arq_mun.exists():
        mun = gpd.read_file(arq_mun)
    else:
        mun = com_retentativa(lambda: geobr.read_municipality(year=2022, simplified=False))
        mun = mun.rename(columns={"code_muni": "codigo_ibge", "name_muni": "nome_municipio",
                                  "abbrev_state": "uf_sigla"})
        mun["codigo_ibge"] = mun["codigo_ibge"].astype("int64").astype(str)
        mun = mun[["codigo_ibge", "nome_municipio", "uf_sigla", "geometry"]]
        mun.to_file(arq_mun, driver="GPKG")
    mun["codigo_ibge"] = mun["codigo_ibge"].astype(str)
    print(f"municípios: {len(mun)}")

    # UFs pela dissolução da malha municipal (contornos idênticos aos municípios)
    uf = mun[["uf_sigla", "geometry"]].dissolve(by="uf_sigla").reset_index()
    uf["regiao"] = uf["uf_sigla"].map(REGIAO)
    uf.to_file(DIR_LIMITES / "ufs.gpkg", driver="GPKG")
    print(f"UFs: {len(uf)}")

    bio = com_retentativa(lambda: geobr.read_biomes(year=2019)).rename(columns={"name_biome": "bioma"})
    bio = bio[bio["bioma"] != "Sistema Costeiro"][["bioma", "geometry"]].reset_index(drop=True)
    bio.to_file(DIR_LIMITES / "biomas.gpkg", driver="GPKG")
    print(f"biomas: {bio['bioma'].tolist()}")

    # Países da América do Sul (Natural Earth 1:10m) para o mapa de localização
    import cartopy.io.shapereader as shpreader
    shp = shpreader.natural_earth(resolution="10m", category="cultural", name="admin_0_countries")
    paises = gpd.read_file(shp)
    paises = paises[paises["CONTINENT"].isin(["South America"]) | paises["NAME"].isin(["France"])]
    paises[["NAME", "geometry"]].to_file(DIR_LIMITES / "paises_am_sul.gpkg", driver="GPKG")

    # Bioma predominante (IBGE 2024)
    pred = pd.read_csv(io.BytesIO(baixar(URL_PRED)), sep=";", encoding="utf-8-sig")
    print("colunas bioma predominante:", pred.columns.tolist())
    pred = pred.rename(columns={"Geocódigo": "codigo_ibge", "Bioma predominante": "bioma"})
    pred["codigo_ibge"] = pred["codigo_ibge"].astype(str).str.strip()

    # Municípios interbioma (lista IBGE 250 mil: um registro por par município-bioma)
    lista = pd.read_excel(io.BytesIO(baixar(URL_LISTA)))
    print("colunas lista interbioma:", lista.columns.tolist())
    col = [c for c in lista.columns if "geo" in c.lower() or "cod" in c.lower()][0]
    n = lista.groupby(lista[col].astype(str).str.strip()).size()
    inter = set(n[n > 1].index)

    tab = mun[["codigo_ibge", "nome_municipio", "uf_sigla"]].merge(
        pred[["codigo_ibge", "bioma"]], on="codigo_ibge", how="left")
    tab["interbioma"] = tab["codigo_ibge"].isin(inter)
    tab["uf_check"] = tab["codigo_ibge"].str[:2].map(UF_POR_CODIGO)
    assert (tab["uf_check"] == tab["uf_sigla"]).all()
    tab = tab.drop(columns="uf_check")
    print(f"sem bioma: {tab['bioma'].isna().sum()}  interbioma: {tab['interbioma'].sum()}")
    print(tab["bioma"].value_counts())
    tab.to_csv(DIR_LIMITES / "bioma_municipio.csv", index=False)


if __name__ == "__main__":
    main()

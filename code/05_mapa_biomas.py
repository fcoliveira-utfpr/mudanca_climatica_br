"""Figura 1 — Mapa dos biomas brasileiros (contornos IBGE 2019), sem título.

Estilo inspirado na figura usada anteriormente no artigo: caixa "LEGENDA" com os biomas,
barra de escala 0-250-500 km e seta norte (desenho de detalhes/north.svg), países vizinhos
e oceano ao fundo, grade de coordenadas. Projeção policônica (SIRGAS 2000, EPSG:5880).
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Polygon, Rectangle
from pyproj import Transformer
from shapely.geometry import LineString, box

from config import CORES_BIOMA, CRS_MAPA, DIR_LIMITES, salvar

LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -75.5, -29.0, -34.8, 6.8
COR_OCEANO = "#d4e8f4"
COR_PAIS = "#e7e7e5"
COR_BORDA_PAIS = "#8c8c8c"
COR_UF = "#5f5f5f"

tr = Transformer.from_crs("EPSG:4326", CRS_MAPA, always_xy=True)


def proj(lon, lat):
    return tr.transform(lon, lat)


def main():
    bio = gpd.read_file(DIR_LIMITES / "biomas.gpkg").to_crs(CRS_MAPA)
    uf = gpd.read_file(DIR_LIMITES / "ufs.gpkg").to_crs(CRS_MAPA)
    paises = gpd.read_file(DIR_LIMITES / "paises_am_sul.gpkg").to_crs(CRS_MAPA)
    uf["geometry"] = uf.geometry.simplify(500)
    bio["geometry"] = bio.geometry.simplify(300)

    # Moldura: retângulo no plano projetado que contém a caixa geográfica
    lons = np.r_[np.linspace(LON_MIN, LON_MAX, 50), np.full(50, LON_MAX), np.linspace(LON_MAX, LON_MIN, 50), np.full(50, LON_MIN)]
    lats = np.r_[np.full(50, LAT_MIN), np.linspace(LAT_MIN, LAT_MAX, 50), np.full(50, LAT_MAX), np.linspace(LAT_MAX, LAT_MIN, 50)]
    xs, ys = proj(lons, lats)
    x0, x1 = np.percentile(xs, 3), np.percentile(xs, 97)
    y0, y1 = np.min(ys) + 0.2e5, np.max(ys) - 0.2e5
    x0, x1 = proj(LON_MIN + 1.0, -14)[0], proj(LON_MAX - 0.3, -14)[0]
    moldura = box(x0, y0, x1, y1)

    fig, ax = plt.subplots(figsize=(8.0, 8.6))
    ax.set_facecolor(COR_OCEANO)
    paises.clip(moldura).plot(ax=ax, color=COR_PAIS, edgecolor=COR_BORDA_PAIS, linewidth=0.6, zorder=1)

    # Graticulado (10°) + Equador e Trópico de Capricórnio tracejados
    for lon in range(-80, -29, 10):
        la = np.linspace(-40, 10, 200)
        ln = LineString(np.c_[proj(np.full_like(la, lon), la)]).intersection(moldura)
        if ln.geom_type == "LineString" and ln.length > 0.5 * (y1 - y0):
            ax.plot(*ln.xy, color="#7a9bb8", lw=0.4, zorder=2)
            topo = ln.coords[-1]
            base = ln.coords[0]
            rot = f"{abs(lon)}°W"
            ax.text(topo[0], y1 + 0.25e5, rot, ha="center", va="bottom", fontsize=8)
            ax.text(base[0], y0 - 0.25e5, rot, ha="center", va="top", fontsize=8)
    for lat in range(-30, 11, 10):
        lo = np.linspace(-85, -25, 200)
        ln = LineString(np.c_[proj(lo, np.full_like(lo, lat))]).intersection(moldura)
        if not ln.is_empty:
            ax.plot(*ln.xy, color="#7a9bb8", lw=0.4, zorder=2)
            rot = "0°" if lat == 0 else f"{abs(lat)}°S" if lat < 0 else f"{lat}°N"
            ax.text(x0 - 0.25e5, ln.coords[0][1], rot, ha="right", va="center", fontsize=8)
            ax.text(x1 + 0.25e5, ln.coords[-1][1], rot, ha="left", va="center", fontsize=8)
    lo = np.linspace(-85, -25, 200)
    trop = LineString(np.c_[proj(lo, np.full_like(lo, -23.44))]).intersection(moldura)
    ax.plot(*trop.xy, color="#4f7ea8", lw=0.6, ls=(0, (5, 4)), zorder=4)
    xt, yt = proj(-70.0, -23.44)
    ax.text(xt, yt + 0.25e5, "Trópico de Capricórnio", fontsize=7, ha="center", va="bottom", color="#24425e", zorder=6)
    xe, ye = proj(-33.0, 0)
    ax.text(xe, ye + 0.25e5, "Equador", fontsize=7, ha="center", va="bottom", color="#24425e", zorder=6)

    # Biomas, UFs e fronteira do Brasil
    for _, r in bio.iterrows():
        gpd.GeoSeries([r.geometry]).plot(ax=ax, color=CORES_BIOMA[r["bioma"]], linewidth=0, zorder=3)
    uf.boundary.plot(ax=ax, color=COR_UF, linewidth=0.35, alpha=0.7, zorder=4)
    uf.dissolve().boundary.plot(ax=ax, color="#3d3d3d", linewidth=0.7, zorder=5)

    # Rótulos dos biomas
    rot_bio = {
        "Amazônia": ((-62.5, -4.5), "white"),
        "Cerrado": ((-48.5, -13.0), "#4a2a07"),
        "Caatinga": ((-40.3, -7.4), "#4a3510"),
        "Mata Atlântica": ((-49.3, -25.3), "black"),
        "Pampa": ((-53.8, -30.6), "#26350c"),
    }
    for nome, ((lo_, la_), cor) in rot_bio.items():
        ax.text(*proj(lo_, la_), nome.upper(), fontsize=10.5, fontweight="bold", color=cor,
                ha="center", va="center", zorder=7)
    xp, yp = proj(-57.0, -18.6)
    ax.annotate("PANTANAL", xy=(xp, yp), xytext=proj(-63.0, -20.6), fontsize=10.5, fontweight="bold",
                ha="center", va="center", zorder=7,
                arrowprops=dict(arrowstyle="-", lw=0.8, color="black"))

    # Países e oceanos
    nomes = {"Venezuela": (-65.5, 5.6), "Colômbia": (-71.8, 2.6), "Guiana": (-58.8, 5.4),
             "Suriname": (-56.2, 4.3), "Guiana\nFrancesa": (-53.0, 3.2), "Peru": (-72.6, -11.6),
             "Bolívia": (-64.5, -14.8), "Paraguai": (-58.4, -23.6), "Argentina": (-62.5, -28.5),
             "Uruguai": (-55.8, -32.8)}
    for n, (lo_, la_) in nomes.items():
        ax.text(*proj(lo_, la_), n, fontsize=7.5, ha="center", va="center", color="#333333", zorder=6,
                linespacing=0.9)
    for (lo_, la_) in [(-36.0, 2.5), (-34.5, -14.5)]:
        ax.text(*proj(lo_, la_), "OCEANO\nATLÂNTICO", fontsize=9, style="italic", color="#245f91",
                ha="center", va="center", zorder=6)

    # ---- Caixa de legenda (canto inferior esquerdo) ----
    u = 0.315 * (y1 - y0)  # unidade de layout da legenda
    lw_, lh = 0.235 * (x1 - x0), 1.10 * u
    lx0, ly0 = x1 - 0.02 * (x1 - x0) - lw_, y0 + 0.012 * (y1 - y0)
    ax.add_patch(Rectangle((lx0, ly0), lw_, lh, facecolor="white", edgecolor="#555555", lw=0.8, zorder=8))
    ax.text(lx0 + 0.07 * lw_, ly0 + lh - 0.07 * u, "LEGENDA", fontsize=10, fontweight="bold",
            va="center", zorder=9)
    ordem = ["Amazônia", "Cerrado", "Caatinga", "Mata Atlântica", "Pantanal", "Pampa"]
    sw, sh = 0.13 * lw_, 0.065 * u
    for i, nome in enumerate(ordem):
        yy = ly0 + lh - 0.17 * u - i * 0.095 * u
        ax.add_patch(Rectangle((lx0 + 0.07 * lw_, yy - sh / 2), sw, sh, facecolor=CORES_BIOMA[nome],
                               edgecolor="none", zorder=9))
        ax.text(lx0 + 0.07 * lw_ + sw + 0.05 * lw_, yy, nome, fontsize=9, va="center", zorder=9)

    # Barra de escala 0-250-500 km (segmentos alternados)
    bx, by = lx0 + 0.07 * lw_, ly0 + 0.25 * u
    seg = 125e3 * 0.98  # leve compensação do fator de escala da policônica fora do meridiano central
    for k in range(4):
        ax.add_patch(Rectangle((bx + k * seg, by), seg, 0.022 * u, facecolor="black" if k % 2 == 0 else "white",
                               edgecolor="black", lw=0.6, zorder=9))
    for k, txt in [(0, "0"), (2, "250"), (4, "500")]:
        ax.text(bx + k * seg, by + 0.045 * u, txt, fontsize=7.5, ha="center", va="bottom", zorder=9)
    ax.text(bx + 4 * seg + 0.04 * lw_, by + 0.011 * u, "km", fontsize=7.5, ha="left", va="center", zorder=9)

    # Seta norte (geometria de detalhes/north.svg, viewBox 500x500)
    nx, ny, esc = lx0 + 0.84 * lw_, ly0 + 0.235 * u, 0.00042 * u
    def p(x, y):
        return (nx + (x - 250) * esc, ny + (390 - y) * esc)
    ax.add_patch(Polygon([p(250, 190), p(250, 350), p(145, 390)], closed=True, facecolor="white",
                         edgecolor="black", lw=1.0, joinstyle="miter", zorder=9))
    ax.add_patch(Polygon([p(250, 190), p(355, 390), p(250, 350)], closed=True, facecolor="black",
                         edgecolor="black", lw=0.4, zorder=9))
    ax.text(*p(250, 125), "N", fontsize=10, fontweight="bold", ha="center", va="center", zorder=9)

    ax.text(lx0 + 0.07 * lw_, ly0 + 0.04 * u, "Fonte: IBGE (2019)\nProjeção Policônica\nSIRGAS 2000",
            fontsize=6.8, va="bottom", zorder=9, linespacing=1.1)

    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_edgecolor("black"); s.set_linewidth(0.9)
    ax.grid(False)
    salvar(fig, "fig01_mapa_biomas")


if __name__ == "__main__":
    main()

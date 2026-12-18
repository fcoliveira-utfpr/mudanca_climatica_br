"""Figuras de resultados (português, sem título, vírgula decimal, painéis (a), (b)...)."""
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Patch, Polygon, Rectangle

from config import (CORES_BIOMA, CRS_MAPA, DIR_LIMITES, DIR_PROC, DIR_RESULT, MESES, VAR_ORDER, VARS, estilo,
                    salvar)

LETRAS = "abcdefghijklmnopqrstuvwxyz"


def br(x, casas=None):
    s = f"{x:.{casas}f}" if casas is not None else f"{x:g}"
    return s.replace(".", ",").replace("-", "−")


FMT = mticker.FuncFormatter(lambda x, p: br(round(x, 6)))


def virgula(ax, eixo="y"):
    if "y" in eixo:
        ax.yaxis.set_major_formatter(FMT)
    if "x" in eixo:
        ax.xaxis.set_major_formatter(FMT)


def letra(ax, i, x=-0.02, y=1.02):
    ax.text(x, y, f"({LETRAS[i]})", transform=ax.transAxes, fontsize=11, fontweight="bold",
            ha="right", va="bottom")


def rotulo(v, anual=True):
    m = VARS[v]
    return f"{m['label']} ({m['unit'] if anual else m['unit'].replace('/ano', '/mês')})"


def cbar_virgula(cb):
    ax = getattr(cb, "ax", cb)  # aceita Colorbar ou o eixo da barra de cores
    ax.yaxis.set_major_formatter(FMT)
    ax.xaxis.set_major_formatter(FMT)


def main():
    estilo()
    normal = pd.read_csv(DIR_RESULT / "normais_municipios.csv", dtype={"codigo_ibge": str})
    anual = pd.read_parquet(DIR_PROC / "municipios_anual.parquet")
    mensal = pd.read_parquet(DIR_PROC / "municipios_mensal.parquet")
    t_nac = pd.read_csv(DIR_RESULT / "tendencias_brasil.csv")
    t_bio = pd.read_csv(DIR_RESULT / "tendencias_bioma.csv")
    t_uf = pd.read_csv(DIR_RESULT / "tendencias_uf.csv")
    ser_bio = pd.read_csv(DIR_RESULT / "series_anuais_bioma.csv")
    ser_uf = pd.read_csv(DIR_RESULT / "series_anuais_uf.csv")
    nac = pd.read_csv(DIR_RESULT / "serie_anual_brasil.csv")
    gbio = gpd.read_file(DIR_LIMITES / "biomas.gpkg").to_crs(CRS_MAPA)
    guf = gpd.read_file(DIR_LIMITES / "ufs.gpkg").to_crs(CRS_MAPA)
    gbio["geometry"] = gbio.geometry.simplify(2000)
    guf["geometry"] = guf.geometry.simplify(2000)

    from pyproj import Transformer
    _tr = Transformer.from_crs("EPSG:4326", CRS_MAPA, always_xy=True)
    XLIM = (_tr.transform(-74.6, -9)[0], _tr.transform(-33.9, -6)[0])
    YLIM = (_tr.transform(-54, -34.0)[1], _tr.transform(-60, 5.5)[1])

    def continente(ax):
        ax.set_xlim(*XLIM); ax.set_ylim(*YLIM)
        norte_escala(ax)

    def graticula(ax, passo=10):
        """Meridianos/paralelos (estilo da fig01) e rótulos de longitude (base) e latitude (esquerda)."""
        from shapely.geometry import LineString, box
        x0, x1 = XLIM; y0, y1 = YLIM
        moldura = box(x0, y0, x1, y1)
        base, esq = LineString([(x0, y0), (x1, y0)]), LineString([(x0, y0), (x0, y1)])
        xt, xl, yt, yl = [], [], [], []
        for lon in range(-80, -29, passo):
            la = np.linspace(-40, 10, 200)
            ln = LineString(np.c_[_tr.transform(np.full_like(la, lon), la)])
            vis = ln.intersection(moldura)
            if not vis.is_empty:
                ax.plot(*vis.xy, color="#9a9a9a", lw=0.4, zorder=0.5)
            pt = ln.intersection(base)
            if pt.geom_type == "Point":
                xt.append(pt.x); xl.append(f"{abs(lon)}°W")
        for lat in range(-30, 11, passo):
            lo = np.linspace(-85, -25, 200)
            ln = LineString(np.c_[_tr.transform(lo, np.full_like(lo, lat))])
            vis = ln.intersection(moldura)
            if not vis.is_empty:
                ax.plot(*vis.xy, color="#9a9a9a", lw=0.4, zorder=0.5)
            pt = ln.intersection(esq)
            if pt.geom_type == "Point":
                yt.append(pt.y); yl.append("0°" if lat == 0 else f"{abs(lat)}°S" if lat < 0 else f"{lat}°N")
        ax.set_xticks(xt, xl, fontsize=8); ax.set_yticks(yt, yl, fontsize=8)
        ax.tick_params(length=3, width=0.6)
        for sp in ax.spines.values():
            sp.set_visible(True); sp.set_linewidth(0.6); sp.set_color("black")
        ax.grid(False)

    def norte_escala(ax):
        """Seta norte (detalhes/north.svg) e escala 0-250-500 km no canto inferior esquerdo."""
        x0, x1 = XLIM; y0, y1 = YLIM
        bx, by = x0 + 0.04 * (x1 - x0), y0 + 0.05 * (y1 - y0)
        seg = 125e3 * 0.98
        h = 0.010 * (y1 - y0)
        for k in range(4):
            ax.add_patch(Rectangle((bx + k * seg, by), seg, h, facecolor="black" if k % 2 == 0 else "white",
                                   edgecolor="black", lw=0.6, zorder=9))
        for k, txt in [(0, "0"), (2, "250"), (4, "500")]:
            ax.text(bx + k * seg, by + 1.8 * h, txt, fontsize=7.5, ha="center", va="bottom", zorder=9)
        ax.text(bx + 4 * seg + 0.012 * (x1 - x0), by + h / 2, "km", fontsize=7.5, ha="left", va="center",
                zorder=9)
        # seta norte acima da escala, centrada nela
        esc = 0.00022 * (y1 - y0)
        nx, ny = bx + 2 * seg, by + 0.06 * (y1 - y0)
        def p(x, y):
            return (nx + (x - 250) * esc, ny + (390 - y) * esc)
        ax.add_patch(Polygon([p(250, 190), p(250, 350), p(145, 390)], closed=True, facecolor="white",
                             edgecolor="black", lw=0.9, joinstyle="miter", zorder=9))
        ax.add_patch(Polygon([p(250, 190), p(355, 390), p(250, 350)], closed=True, facecolor="black",
                             edgecolor="black", lw=0.4, zorder=9))
        ax.text(*p(250, 130), "N", fontsize=9, fontweight="bold", ha="center", va="center", zorder=9)

    ordem_bio = normal.groupby("bioma")["Tmed"].mean().sort_values(ascending=False).index.tolist()
    ordem_uf = normal.groupby("uf_sigla")["Tmed"].mean().sort_values(ascending=False).index.tolist()
    pal_bio = [CORES_BIOMA[b] for b in ordem_bio]

    # ---------- Fig. 2: boxplots por bioma ----------
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        sns.boxplot(data=normal, x="bioma", y=v, order=ordem_bio, hue="bioma", hue_order=ordem_bio,
                    palette=pal_bio, legend=False, fliersize=2, linewidth=0.8, ax=ax)
        ax.set_xlabel(""); ax.set_ylabel(rotulo(v))
        ax.tick_params(axis="x", rotation=20)
        virgula(ax); letra(ax, i)
    fig.tight_layout()
    salvar(fig, "fig02_boxplot_bioma")

    # ---------- Fig. 3 e 5: heatmaps z-score ----------
    def heat_z(chave, ordem, figsize, nome):
        med = normal.groupby(chave)[VAR_ORDER].mean().loc[ordem]
        z = (med - med.mean()) / med.std()
        anot = np.vectorize(lambda x: br(x, 1))(med.values)
        quebra = {"Tmed": "Temperatura\nmédia do ar", "pr": "Precipitação", "etp": "Evapotranspiração\npotencial",
                  "deficit": "Déficit\nhídrico"}
        z.columns = [f"{quebra[v]}\n({VARS[v]['unit']})" for v in VAR_ORDER]
        fig, ax = plt.subplots(figsize=figsize)
        hm = sns.heatmap(z, cmap="RdBu_r", center=0, annot=anot, fmt="", linewidths=0.4, linecolor="white",
                         cbar_kws={"label": "Desvio padronizado (escore z)"}, ax=ax, annot_kws={"fontsize": 9})
        cbar_virgula(hm.collections[0].colorbar)
        ax.set_ylabel(""); ax.tick_params(axis="x", labelsize=11, rotation=0); ax.tick_params(axis="y", rotation=0)
        fig.tight_layout()
        salvar(fig, nome)

    heat_z("bioma", ordem_bio, (8, 4.8), "suplementar/figS01_heatmap_bioma")
    heat_z("uf_sigla", ordem_uf, (8, 11), "fig04_heatmap_uf")

    # ---------- Fig. 4 e 6: mapas coropléticos (média por bioma / UF) ----------
    def mapas(gdf, chave, nome):
        med = normal.groupby(chave)[VAR_ORDER].mean().reset_index()
        g = gdf.merge(med, on=chave)
        fig, axes = plt.subplots(2, 2, figsize=(11, 11))
        for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
            g.plot(column=v, cmap=VARS[v]["cmap"], edgecolor="white", linewidth=0.5, ax=ax, legend=True,
                   legend_kwds={"label": rotulo(v), "shrink": 0.6, "orientation": "horizontal", "pad": 0.05})
            cbar_virgula(fig.axes[-1])
            continente(ax); graticula(ax); letra(ax, i, x=0.075, y=0.95)
        fig.tight_layout()
        salvar(fig, nome)

    mapas(gbio, "bioma", "suplementar/figS02_mapa_normais_bioma")
    mapas(guf, "uf_sigla", "suplementar/figS03_mapa_normais_uf")

    # ---------- Fig. 7: Tmed bioma x UF ----------
    piv = normal.pivot_table(index="bioma", columns="uf_sigla", values="Tmed", aggfunc="mean").reindex(ordem_bio)
    cnt = normal.pivot_table(index="bioma", columns="uf_sigla", values="codigo_ibge", aggfunc="count").reindex(ordem_bio)
    anot = np.where(piv.isna(), "", np.vectorize(lambda x: br(x, 1))(piv.fillna(0).values))
    fig, ax = plt.subplots(figsize=(16, 4.6))
    hm = sns.heatmap(piv, cmap="RdYlBu_r", annot=anot, fmt="", mask=piv.isna(), linewidths=0.3,
                     linecolor="white", cbar_kws={"label": "Temperatura média do ar (°C)"}, ax=ax,
                     annot_kws={"fontsize": 8})
    cbar_virgula(hm.collections[0].colorbar)
    ax.set_xlabel("Unidade da Federação"); ax.set_ylabel(""); ax.grid(False)
    fig.tight_layout()
    salvar(fig, "fig05_tmed_bioma_uf")

    # ---------- Fig. 8: ciclo sazonal médio nacional ----------
    ciclo = mensal.groupby("mes")[VAR_ORDER].mean()
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    cores = {"Tmed": "#c0392b", "pr": "#2471a3", "etp": "#d68910", "deficit": "#922b21"}
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        ax.plot(MESES, ciclo[v], marker="o", color=cores[v])
        ax.fill_between(MESES, ciclo[v], ciclo[v].min() if v == "Tmed" else 0, color=cores[v], alpha=0.15)
        ax.set_ylabel(rotulo(v, anual=False)); virgula(ax); letra(ax, i)
    fig.tight_layout()
    salvar(fig, "suplementar/figS04_ciclo_sazonal")

    # ---------- Fig. 9: heatmap ano x mês ----------
    fig, axes = plt.subplots(1, 4, figsize=(18, 8.5), sharey=True)
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        piv = mensal.pivot_table(index="ano", columns="mes", values=v, aggfunc="mean")
        piv.columns = MESES
        hm = sns.heatmap(piv, cmap=VARS[v]["cmap"], ax=ax, linewidths=0.15,
                         cbar_kws={"label": rotulo(v, anual=False), "orientation": "horizontal", "pad": 0.06})
        cbar_virgula(hm.collections[0].colorbar)
        ax.set_xlabel(""); ax.set_ylabel("Ano" if i == 0 else ""); ax.tick_params(axis="x", rotation=90)
        ax.tick_params(axis="y", rotation=0); letra(ax, i)
    fig.tight_layout()
    salvar(fig, "fig06_heatmap_ano_mes")

    # ---------- Fig. 10: séries anuais por bioma (4 variáveis x 6 biomas) ----------
    fig, axes = plt.subplots(4, 6, figsize=(20, 12), sharex=True, sharey="row")
    for r, v in enumerate(VAR_ORDER):
        for c, b in enumerate(ordem_bio):
            ax = axes[r, c]
            s = ser_bio[ser_bio.bioma == b]
            ax.plot(s.ano, s[v], color=CORES_BIOMA[b], lw=1.4)
            ax.plot(nac.ano, nac[v], color="black", lw=0.8, ls="--", alpha=0.6)
            t = t_bio[(t_bio.bioma == b) & (t_bio.variavel == v)].iloc[0]
            if t.significativo:
                ax.plot(s.ano, t.intercepto + t.sen_slope * (s.ano - s.ano.min()), color="red", lw=1.2)
            if r == 0:
                ax.set_title(b, fontsize=11, fontweight="bold")
            if c == 0:
                ax.set_ylabel(rotulo(v), fontsize=9)
            virgula(ax); ax.tick_params(labelsize=8)
    fig.legend(handles=[plt.Line2D([], [], color="gray", lw=1.4, label="Média do bioma"),
                        plt.Line2D([], [], color="black", ls="--", lw=0.8, label="Média nacional"),
                        plt.Line2D([], [], color="red", lw=1.2, label="Tendência de Sen (p < 0,05)")],
               loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "fig08_series_bioma")

    # ---------- Fig. 8B: mesmas séries em retrato (6 biomas x 4 variáveis), legível na largura da página ----------
    fig, axes = plt.subplots(6, 4, figsize=(7.5, 9.5), sharex=True, sharey="col")
    for r, b in enumerate(ordem_bio):
        for c, v in enumerate(VAR_ORDER):
            ax = axes[r, c]
            s = ser_bio[ser_bio.bioma == b]
            ax.plot(nac.ano, nac[v], color="black", lw=0.7, ls="--", alpha=0.6)
            ax.plot(s.ano, s[v], color=CORES_BIOMA[b], lw=1.2)
            t = t_bio[(t_bio.bioma == b) & (t_bio.variavel == v)].iloc[0]
            if t.significativo:
                ax.plot(s.ano, t.intercepto + t.sen_slope * (s.ano - s.ano.min()), color="red", lw=1.3)
            ax.yaxis.set_major_locator(mticker.MaxNLocator(4)); virgula(ax)
            ax.set_xticks([1995, 2005, 2015]); ax.tick_params(labelsize=7); ax.grid(lw=0.4)
            if r == 0:
                ax.set_title(f"{VARS[v]['label']}\n({VARS[v]['unit']})", fontsize=8.5)
            if c == 0:
                ax.set_ylabel(b, fontsize=9, fontweight="bold")
    fig.legend(handles=[plt.Line2D([], [], color="gray", lw=1.2, label="Média do bioma"),
                        plt.Line2D([], [], color="black", ls="--", lw=0.7, label="Média nacional"),
                        plt.Line2D([], [], color="red", lw=1.3, label="Tendência de Sen (p < 0,05)")],
               loc="lower center", ncol=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.005))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "fig08B_tendencia_uf")

    # ---------- Fig. 11: séries anuais de Tmed por UF ----------
    for v in VAR_ORDER:
        ufs = sorted(ser_uf.uf_sigla.unique())
        fig, axes = plt.subplots(6, 5, figsize=(16, 15), sharex=True)
        for ax, uf in zip(axes.flat, ufs):
            s = ser_uf[ser_uf.uf_sigla == uf]
            ax.plot(s.ano, s[v], color="#333333", lw=1.2)
            ax.plot(nac.ano, nac[v], color="red", lw=0.8, ls="--", alpha=0.6)
            ax.set_title(uf, fontsize=10, fontweight="bold"); ax.tick_params(labelsize=7); virgula(ax)
        for ax in axes.flat[len(ufs):]:
            ax.set_axis_off()
        fig.supylabel(rotulo(v))
        fig.legend(handles=[plt.Line2D([], [], color="#333333", label="Média da UF"),
                            plt.Line2D([], [], color="red", ls="--", label="Média nacional")],
                   loc="lower right", bbox_to_anchor=(0.9, 0.06), frameon=False)
        fig.tight_layout()
        salvar(fig, f"suplementar/figS{VAR_ORDER.index(v) + 6:02d}_series_uf_{v}")

    # ---------- Fig. 12: tendência nacional ----------
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        t = t_nac[t_nac.variavel == v].iloc[0]
        ax.plot(nac.ano, nac[v], marker="o", ms=3.5, color="#333333")
        ax.plot(nac.ano, t.intercepto + t.sen_slope * (nac.ano - nac.ano.min()), color="red", lw=2,
                label=f"Sen = {br(t.sen_slope, 3 if v == 'Tmed' else 2)} {VARS[v]['unit'].split('/')[0]}/ano\n"
                      f"p = {br(t.p_valor, 3)} ({t.tendencia.lower()})")
        ax.set_ylabel(rotulo(v)); ax.legend(fontsize=8.5, loc="best"); virgula(ax); letra(ax, i)
    fig.tight_layout()
    salvar(fig, "fig07_tendencia_nacional")

    # ---------- Fig. 13 e 14: mapas de tendência ----------
    def mapas_tend(gdf, tab, chave, nome):
        fig, axes = plt.subplots(2, 2, figsize=(11, 11))
        for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
            g = gdf.merge(tab[tab.variavel == v], on=chave)
            vmax = g["sen_slope"].abs().max()
            g.plot(column="sen_slope", cmap="RdBu" if v == "pr" else "RdBu_r",
                   norm=TwoSlopeNorm(0, -vmax, vmax), edgecolor="white", linewidth=0.5, ax=ax, legend=True,
                   legend_kwds={"label": f"{VARS[v]['label']}: declividade de Sen ({VARS[v]['unit'].split('/')[0]}/ano)",
                                "shrink": 0.6, "orientation": "horizontal", "pad": 0.05})
            cbar_virgula(fig.axes[-1])
            sig = g[g.significativo]
            if len(sig):
                sig.boundary.plot(ax=ax, color="black", linewidth=1.5)
            continente(ax); graticula(ax)
            letra(ax, i, x=0.075, y=0.95)
        fig.tight_layout()
        salvar(fig, nome)

    mapas_tend(gbio, t_bio, "bioma", "suplementar/figS05_tendencia_bioma")

    # ---------- Fig. 8C: heatmap das tendências por bioma (Tabela 4 em forma gráfica) ----------
    # Cor = declividade de Sen relativa ao maior |Q| da coluna (unidades diferentes por coluna);
    # vermelho = mais quente/seco (na precipitação o sinal é invertido); * = p < 0,05.
    cab = {v: f"{VARS[v]['label']}\n({VARS[v]['unit'].split('/')[0]} ano⁻¹)" for v in VAR_ORDER}
    q = t_bio.pivot(index="bioma", columns="variavel", values="sen_slope").loc[ordem_bio, VAR_ORDER]
    pv = t_bio.pivot(index="bioma", columns="variavel", values="p_valor").loc[ordem_bio, VAR_ORDER]
    sig = t_bio.pivot(index="bioma", columns="variavel", values="significativo").loc[ordem_bio, VAR_ORDER]
    cor = q / q.abs().max()
    cor["pr"] = -cor["pr"]
    rgba = plt.get_cmap("RdBu_r")((cor.values + 1) / 2)
    rgba[~sig.values.astype(bool), :3] = 0.25 * rgba[~sig.values.astype(bool), :3] + 0.75  # não significativo: esmaecido
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.imshow(rgba, aspect="auto")
    for r in range(len(ordem_bio)):
        for c, v in enumerate(VAR_ORDER):
            val = q.iloc[r, c]
            txt = br(val, 4 if v == "Tmed" else 2) + ("*" if sig.iloc[r, c] else "")
            pp_ = pv.iloc[r, c]
            ptx = "p < 0,001" if pp_ < 0.001 else f"p = {br(pp_, 4 if 0.045 < pp_ < 0.055 else 3)}"
            claro = sig.iloc[r, c] and abs(cor.iloc[r, c]) > 0.6
            ax.text(c, r - 0.12, txt, ha="center", va="center", fontsize=11,
                    fontweight="bold" if sig.iloc[r, c] else "normal", color="white" if claro else "black")
            ax.text(c, r + 0.22, ptx, ha="center", va="center", fontsize=8,
                    color="white" if claro else "#444444")
    ax.set_xticks(range(len(VAR_ORDER)), [cab[v] for v in VAR_ORDER], fontsize=9)
    ax.set_yticks(range(len(ordem_bio)), ordem_bio, fontsize=10)
    ax.xaxis.tick_top(); ax.tick_params(length=0); ax.grid(False)
    ax.set_xticks(np.arange(-0.5, len(VAR_ORDER)), minor=True)
    ax.set_yticks(np.arange(-0.5, len(ordem_bio)), minor=True)
    ax.grid(which="minor", color="white", lw=2); ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.tight_layout()
    salvar(fig, "fig08C_heatmap_tendencia_bioma")
    mapas_tend(guf, t_uf, "uf_sigla", "fig09_tendencia_uf")

    # ---------- malha municipal simplificada (cache) ----------
    arq = DIR_LIMITES / "municipios_simplificados.gpkg"
    if not arq.exists():
        m = gpd.read_file(DIR_LIMITES / "municipios.gpkg").to_crs(CRS_MAPA)
        m["geometry"] = m.geometry.simplify(1500)
        m.to_file(arq, driver="GPKG")
    gmun = gpd.read_file(arq)
    gmun["codigo_ibge"] = gmun["codigo_ibge"].astype(str)

    # ---------- Fig. 15: normais municipais com extremos e anomalias intrabioma ----------
    ext = pd.read_csv(DIR_RESULT / "extremos_anomalias_municipios.csv", dtype={"codigo_ibge": str})
    gn = gmun.merge(normal, on="codigo_ibge")
    pts = gn.set_index("codigo_ibge").geometry.representative_point()
    # (marcador, cor de preenchimento, cor da borda, tamanho, rótulo)
    estilos = {"maior_valor_absoluto": ("*", "#d7191c", "black", 210, "5 maiores valores"),
               "menor_valor_absoluto": ("o", "#08306b", "white", 75, "5 menores valores"),
               "anomalia_positiva_intrabioma": ("^", "white", "black", 95, "5 maiores anomalias no bioma (z > 0)"),
               "anomalia_negativa_intrabioma": ("v", "white", "black", 95, "5 maiores anomalias no bioma (z < 0)")}
    fig, axes = plt.subplots(2, 2, figsize=(12, 12.5))
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        gn.plot(column=v, cmap=VARS[v]["cmap"], linewidth=0, ax=ax, legend=True,
                legend_kwds={"label": rotulo(v), "shrink": 0.6, "orientation": "horizontal", "pad": 0.05})
        cbar_virgula(fig.axes[-1])
        gbio.boundary.plot(ax=ax, color="black", linewidth=0.5)
        for cat, (mk_, cor, borda, tam, lab) in estilos.items():
            cods = ext[(ext.variavel == v) & (ext.categoria == cat)].codigo_ibge
            pp = pts.loc[cods]
            ax.scatter(pp.x, pp.y, marker=mk_, s=tam, facecolor=cor, edgecolor=borda,
                       linewidth=1.4 if mk_ in "^v" else 0.7, zorder=5, label=lab)
        continente(ax); graticula(ax); letra(ax, i, x=0.075, y=0.95)
    h, l = axes.flat[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, frameon=False, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    salvar(fig, "fig03_normais_municipios_extremos")

    # ---------- Fig. 16: tendências municipais (cor apenas onde p < 0,05) ----------
    t_mun = pd.read_csv(DIR_RESULT / "tendencias_municipios.csv", dtype={"codigo_ibge": str})
    fig, axes = plt.subplots(2, 2, figsize=(12, 12.5))
    for i, (ax, v) in enumerate(zip(axes.flat, VAR_ORDER)):
        g = gmun.merge(t_mun[t_mun.variavel == v], on="codigo_ibge")
        vmax = np.nanpercentile(g["sen_slope"].abs(), 98)
        g[~g.significativo].plot(ax=ax, color="#e3e3e3", linewidth=0)
        g[g.significativo].plot(column="sen_slope", cmap="RdBu" if v == "pr" else "RdBu_r",
                                norm=TwoSlopeNorm(0, -vmax, vmax), linewidth=0, ax=ax, legend=True,
                                legend_kwds={"label": f"{VARS[v]['label']}: declividade de Sen "
                                                      f"({VARS[v]['unit'].split('/')[0]}/ano)",
                                             "shrink": 0.6, "orientation": "horizontal", "pad": 0.05,
                                             "extend": "both"})
        cbar_virgula(fig.axes[-1])
        gbio.boundary.plot(ax=ax, color="black", linewidth=0.5)
        continente(ax); graticula(ax); letra(ax, i, x=0.075, y=0.95)
    fig.legend(handles=[Patch(facecolor="#e3e3e3", label="Sem tendência significativa (p ≥ 0,05)")],
               loc="lower center", frameon=False, bbox_to_anchor=(0.5, -0.0))
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    salvar(fig, "fig10_tendencia_municipios")


if __name__ == "__main__":
    main()

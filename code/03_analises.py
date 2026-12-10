"""Normais, estatísticas por bioma/UF, robustez interbioma e tendências (Mann-Kendall + Sen).

Entradas: dados/processados/*.parquet e dados/limites/bioma_municipio.csv
Saídas em resultados/: tabelas CSV + resultados_climas_brasil_xavier.xlsx
"""
import numpy as np
import pandas as pd
import pymannkendall as mk

from config import DIR_LIMITES, DIR_PROC, DIR_RESULT, VAR_ORDER, VARS

TEND_PT = {"increasing": "Crescente", "decreasing": "Decrescente", "no trend": "Sem tendência"}


def carregar():
    mensal = pd.read_parquet(DIR_PROC / "municipios_mensal.parquet")
    nbhc = pd.read_parquet(DIR_PROC / "municipios_normal_bhc.parquet")
    bio = pd.read_csv(DIR_LIMITES / "bioma_municipio.csv", dtype={"codigo_ibge": str})
    cen = pd.read_csv(DIR_PROC / "municipios_centroides.csv", dtype={"codigo_ibge": str})
    atrib = bio.merge(cen[["codigo_ibge", "longitude", "latitude"]], on="codigo_ibge")
    return mensal, nbhc, atrib


def series_anuais(mensal):
    return (mensal.groupby(["codigo_ibge", "ano"])
            .agg(Tmed=("Tmed", "mean"), pr=("pr", "sum"), etp=("etp", "sum"), deficit=("deficit", "sum"),
                 etr=("etr", "sum"), exc=("exc", "sum"))
            .reset_index())


def normais(nbhc, anual):
    """Normal municipal: Tmed média anual; P e ETP totais anuais; DEF/ETR/EXC do BHC da normal."""
    n = (nbhc.groupby("codigo_ibge")
         .agg(Tmed=("Tmed", "mean"), pr=("pr", "sum"), etp=("etp", "sum"), deficit=("deficit", "sum"),
              etr=("etr", "sum"), exc=("exc", "sum"))
         .reset_index())
    # déficit médio dos BHC anuais (referência; difere do BHC da normal por não-linearidade)
    n = n.merge(anual.groupby("codigo_ibge")["deficit"].mean().rename("deficit_media_anual").reset_index(),
                on="codigo_ibge")
    return n


def tendencia(serie):
    r = mk.original_test(np.asarray(serie, dtype=float))
    return dict(tendencia=TEND_PT[r.trend], p_valor=r.p, sen_slope=r.slope, intercepto=r.intercept, tau=r.Tau,
                significativo=r.p < 0.05)


def tabela_tend(anual_grupo, chave):
    reg = []
    for g, sub in anual_grupo.groupby(chave):
        s = sub.sort_values("ano")
        for v in VAR_ORDER:
            t = tendencia(s[v].to_numpy())
            reg.append({chave: g, "variavel": v, **t, "variacao_30anos": t["sen_slope"] * 30})
    return pd.DataFrame(reg)


def main():
    mensal, nbhc, atrib = carregar()
    anual = series_anuais(mensal).merge(atrib, on="codigo_ibge")
    normal = normais(nbhc, series_anuais(mensal)).merge(atrib, on="codigo_ibge")
    print(f"municípios: {normal.shape[0]}")
    print(normal[VAR_ORDER].describe().round(1))

    ordem_bioma = normal.groupby("bioma")["Tmed"].mean().sort_values(ascending=False).index.tolist()
    ordem_uf = normal.groupby("uf_sigla")["Tmed"].mean().sort_values(ascending=False).index.tolist()

    # Estatística descritiva das normais municipais
    def stats(df, chave, ordem):
        t = df.groupby(chave)[VAR_ORDER].agg(["mean", "std", "min", "max", "count"])
        t.columns = ["_".join(c) for c in t.columns]
        return t.loc[ordem].round(2)

    est_bioma = stats(normal, "bioma", ordem_bioma)
    est_uf = stats(normal, "uf_sigla", ordem_uf)

    # Robustez: sem interbiomas
    puro = normal[~normal["interbioma"]]
    comp = pd.DataFrame(index=ordem_bioma)
    for v in VAR_ORDER:
        a = normal.groupby("bioma")[v].mean()
        b = puro.groupby("bioma")[v].mean()
        comp[f"{v}_todos"] = a
        comp[f"{v}_sem_interbioma"] = b
        comp[f"{v}_dif_pct"] = (b - a) / a * 100
    comp["n_todos"] = normal.groupby("bioma").size()
    comp["n_sem_interbioma"] = puro.groupby("bioma").size()
    comp = comp.round(2)

    # Anomalias intrabioma: escore z de cada município em relação ao seu próprio bioma
    for v in VAR_ORDER:
        g = normal.groupby("bioma")[v]
        normal[f"{v}_z_bioma"] = (normal[v] - g.transform("mean")) / g.transform("std")
    extremos = []
    cols_id = ["codigo_ibge", "nome_municipio", "uf_sigla", "bioma"]
    for v in VAR_ORDER:
        z = f"{v}_z_bioma"
        for cat, sub in [("maior_valor_absoluto", normal.nlargest(5, v)),
                         ("menor_valor_absoluto", normal.nsmallest(5, v)),
                         ("anomalia_positiva_intrabioma", normal.nlargest(5, z)),
                         ("anomalia_negativa_intrabioma", normal.nsmallest(5, z))]:
            t = sub[cols_id + [v, z]].rename(columns={v: "valor", z: "z_bioma"}).copy()
            t.insert(0, "posicao", range(1, len(t) + 1))
            t.insert(0, "categoria", cat)
            t.insert(0, "variavel", v)
            extremos.append(t)
    extremos = pd.concat(extremos, ignore_index=True).round({"valor": 2, "z_bioma": 2})
    print(f"\nmunicípios com |z_bioma| > 3 por variável: "
          f"{ {v: int((normal[f'{v}_z_bioma'].abs() > 3).sum()) for v in VAR_ORDER} }")

    # Contagem e Tmed bioma x UF
    cont = normal.pivot_table(index="bioma", columns="uf_sigla", values="codigo_ibge", aggfunc="count") \
        .reindex(ordem_bioma).fillna(0).astype(int)
    tmed_bu = normal.pivot_table(index="bioma", columns="uf_sigla", values="Tmed", aggfunc="mean") \
        .reindex(ordem_bioma).round(2)

    # Séries agregadas (média dos municípios) e tendências
    nac = anual.groupby("ano")[VAR_ORDER].mean().reset_index()
    nac["grupo"] = "Brasil"
    t_nac = tabela_tend(nac, "grupo")
    ser_bioma = anual.groupby(["bioma", "ano"])[VAR_ORDER].mean().reset_index()
    t_bioma = tabela_tend(ser_bioma, "bioma")
    ser_uf = anual.groupby(["uf_sigla", "ano"])[VAR_ORDER].mean().reset_index()
    t_uf = tabela_tend(ser_uf, "uf_sigla")
    # tendência por município (para mapas)
    t_mun = tabela_tend(anual[["codigo_ibge", "ano"] + VAR_ORDER], "codigo_ibge")

    print("\nTendência nacional:\n", t_nac[["variavel", "tendencia", "p_valor", "sen_slope", "tau"]].round(4))
    print("\nTendência por bioma:\n", t_bioma.pivot(index="bioma", columns="variavel", values="p_valor").round(3))
    for v in VAR_ORDER:
        s = t_mun[t_mun.variavel == v]
        print(f"  {v}: municípios com tend. signif. crescente {((s.significativo) & (s.sen_slope > 0)).mean():.1%}, "
              f"decrescente {((s.significativo) & (s.sen_slope < 0)).mean():.1%}")

    # Resumo das tendências municipais por bioma (% de municípios com tendência significativa)
    tm = t_mun.merge(atrib[["codigo_ibge", "bioma"]], on="codigo_ibge")
    tm["cresc"] = tm.significativo & (tm.sen_slope > 0)
    tm["decresc"] = tm.significativo & (tm.sen_slope < 0)
    res_mun = pd.concat([
        tm.groupby(["bioma", "variavel"]).agg(n=("codigo_ibge", "size"), pct_crescente=("cresc", "mean"),
                                              pct_decrescente=("decresc", "mean"),
                                              sen_mediana=("sen_slope", "median")).reset_index(),
        tm.assign(bioma="Brasil").groupby(["bioma", "variavel"]).agg(
            n=("codigo_ibge", "size"), pct_crescente=("cresc", "mean"), pct_decrescente=("decresc", "mean"),
            sen_mediana=("sen_slope", "median")).reset_index()])
    res_mun[["pct_crescente", "pct_decrescente"]] *= 100
    res_mun = res_mun.round(3)
    print("\nTendências municipais (% de municípios):\n",
          res_mun.pivot(index="bioma", columns="variavel", values="pct_crescente").round(1))

    # Síntese por bioma
    sint = est_bioma[[f"{v}_mean" for v in VAR_ORDER] + ["Tmed_count"]].rename(columns={"Tmed_count": "n_municipios"})
    for v in VAR_ORDER:
        t = t_bioma[t_bioma.variavel == v].set_index("bioma")
        sint[f"{v}_tendencia"] = t["tendencia"]
        sint[f"{v}_sen_slope"] = t["sen_slope"].round(4)
        sint[f"{v}_p"] = t["p_valor"].round(4)

    # Exportação
    normal.to_csv(DIR_RESULT / "normais_municipios.csv", index=False)
    anual.to_parquet(DIR_PROC / "municipios_anual.parquet", index=False)
    ser_bioma.to_csv(DIR_RESULT / "series_anuais_bioma.csv", index=False)
    ser_uf.to_csv(DIR_RESULT / "series_anuais_uf.csv", index=False)
    nac.to_csv(DIR_RESULT / "serie_anual_brasil.csv", index=False)
    for nome, t in [("tendencias_brasil", t_nac), ("tendencias_bioma", t_bioma), ("tendencias_uf", t_uf),
                    ("tendencias_municipios", t_mun), ("tendencias_municipios_resumo", res_mun),
                    ("extremos_anomalias_municipios", extremos)]:
        t.to_csv(DIR_RESULT / f"{nome}.csv", index=False)

    abas = {
        "Estatisticas_Bioma": est_bioma, "Estatisticas_UF": est_uf,
        "Contagem_Bioma_x_UF": cont, "Tmed_Bioma_x_UF": tmed_bu,
        "Robustez_Interbioma": comp,
        "Tendencia_Brasil": t_nac.round(5), "Tendencia_Bioma": t_bioma.round(5), "Tendencia_UF": t_uf.round(5),
        "Sintese_Bioma": sint,
        "Extremos_Anomalias": extremos, "Tend_Municipios_Resumo": res_mun,
    }
    xlsx = DIR_RESULT / "resultados_climas_brasil_xavier.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as w:
        for nome, t in abas.items():
            t.to_excel(w, sheet_name=nome, index=not isinstance(t.index, pd.RangeIndex))
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = load_workbook(xlsx)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
            c.font = Font(bold=True, color="FFFFFF")
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.freeze_panes = "B2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 14
    wb.save(xlsx)
    print(f"\nPlanilha: {xlsx.name}")
    print("\nNormais por bioma:\n", est_bioma[[f"{v}_mean" for v in VAR_ORDER] + ["Tmed_count"]])
    print("\nRobustez:\n", comp[[f"{v}_dif_pct" for v in VAR_ORDER]])


if __name__ == "__main__":
    main()

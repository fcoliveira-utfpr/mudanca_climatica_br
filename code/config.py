"""Configurações compartilhadas: caminhos, períodos, metadados das variáveis e estilo das figuras."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "dados"
DIR_XAVIER = RAIZ / "BR-DWGD_monthly"   # NetCDF mensais do Xavier (BR-DWGD v3.2.4, 1961-2025), fornecidos pelo usuário
DIR_LIMITES = DADOS / "limites"
DIR_PROC = DADOS / "processados"
DIR_RESULT = RAIZ / "resultados"
DIR_FIG = RAIZ / "figuras"
for _d in (DIR_LIMITES, DIR_PROC, DIR_RESULT, DIR_FIG):
    _d.mkdir(parents=True, exist_ok=True)

ANO_INI, ANO_FIM = 1991, 2020
CAD = 100.0  # mm, capacidade de água disponível do BHC

# Metadados das variáveis (rótulos em português, usados em todas as figuras/tabelas)
VARS = {
    "Tmed": dict(label="Temperatura média do ar", curto="Tmed", unit="°C", cmap="RdYlBu_r", agg="mean"),
    "pr": dict(label="Precipitação", curto="P", unit="mm/ano", cmap="YlGnBu", agg="sum"),
    "etp": dict(label="Evapotranspiração potencial", curto="ETP", unit="mm/ano", cmap="YlOrRd", agg="sum"),
    "deficit": dict(label="Déficit hídrico", curto="DEF", unit="mm/ano", cmap="OrRd", agg="sum"),
}
VAR_ORDER = list(VARS)

BIOMAS = ["Amazônia", "Caatinga", "Cerrado", "Mata Atlântica", "Pampa", "Pantanal"]
CORES_BIOMA = {
    "Amazônia": "#1e6b34",
    "Cerrado": "#e88b2e",
    "Caatinga": "#e8b862",
    "Mata Atlântica": "#16805f",
    "Pantanal": "#a24aa6",
    "Pampa": "#a6cf4b",
}

UF_POR_CODIGO = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO",
    "21": "MA", "22": "PI", "23": "CE", "24": "RN", "25": "PB", "26": "PE", "27": "AL",
    "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP", "41": "PR",
    "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF",
}
MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

CRS_MAPA = "EPSG:5880"  # SIRGAS 2000 / Brazil Polyconic


def estilo():
    """Estilo comum das figuras (sem títulos; vão para o artigo)."""
    import matplotlib.pyplot as plt
    import seaborn as sns
    sns.set_theme(style="whitegrid", font_scale=1.0)
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "figure.dpi": 100,
        "axes.formatter.use_locale": False,
    })


def salvar(fig, nome):
    import matplotlib.pyplot as plt
    caminho = DIR_FIG / f"{nome}.png"
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  figura salva: {caminho.relative_to(RAIZ)}")

# Biomas brasileiros e tendências do balanço hídrico (1991 a 2020)

Repositório de dados, scripts e material suplementar do artigo

> **Biomas brasileiros em cenário de aquecimento global: tendência dos elementos do balanço hídrico (1991-2020)**
> Revista Brasileira de Climatologia (submetido).
> Fabricio C. de Oliveira, Universidade Tecnológica Federal do Paraná (UTFPR), Campus Santa Helena.

O trabalho calcula as normais climatológicas de 1991 a 2020 e as tendências de temperatura média do ar (Tmed), precipitação (P), evapotranspiração potencial (ETP) e déficit hídrico (DEF) para os 5.570 municípios brasileiros. Os resultados são agregados por bioma predominante, por unidade da federação (UF) e para o Brasil. A base climática é a grade diária interpolada de Xavier et al. (BR-DWGD, versão 3.2.4, 0,1°), e o déficit hídrico vem do balanço hídrico climatológico (BHC) de Thornthwaite e Mather (1955) com CAD de 100 mm.

## Estrutura do repositório

```
mudanca_climatica_br/
├── code/                      scripts de processamento, na ordem de execução
│   ├── config.py              caminhos, período, CAD, metadados das variáveis e cores dos biomas
│   ├── 01_limites.py          limites territoriais e tabela bioma × município
│   ├── 02_xavier_municipios.py grades do Xavier -> BHC por pixel -> séries municipais
│   ├── 03_analises.py         normais, estatísticas, robustez e tendências
│   ├── 04_figuras.py          Figuras 2 a 10 e Figuras S1 a S9
│   └── 05_mapa_biomas.py      Figura 1 (mapa dos biomas)
├── dados/
│   ├── limites/               limites (IBGE/geobr) e bioma predominante por município
│   └── processados/           séries municipais mensais e anuais (parquet)
├── resultados/                tabelas de resultados (CSV e XLSX)
├── figuras/                   figuras do artigo (PNG, 300 dpi)
│   └── suplementar/           figuras do Material Suplementar (S1 a S9)
├── requirements.txt
├── LICENSE                    licença MIT (código)
├── LICENSE-DADOS.md           licença CC BY 4.0 (dados e figuras)
└── README.md
```

As grades do Xavier (`BR-DWGD_monthly/`, cerca de 1,2 GB) e a malha municipal em resolução completa (`dados/limites/municipios.gpkg`, 262 MB) não estão no repositório por causa do tamanho. As instruções para obtê-las estão abaixo.

## Dados de entrada

| Dado | Fonte | Uso |
|:---|:---|:---|
| Tmax, Tmin, pr e ETo mensais, 1961 a 2025, v3.2.4 | BR-DWGD, Xavier et al. (2022), <https://sites.google.com/site/alexandrecandidoxavierufes/brazilian-daily-weather-gridded-data> | variáveis climáticas |
| Limites municipais (2022) e de biomas (2019) | IBGE, pelo pacote `geobr` | agregação e mapas |
| Bioma predominante por município (2024) | IBGE | atribuição de bioma |
| Municípios em mais de um bioma | IBGE, escala 1:250.000 | análise de robustez |
| Limites de países | Natural Earth 1:10m | mapas |

Os arquivos NetCDF mensais devem ficar na pasta `BR-DWGD_monthly/`, na raiz do repositório, com os nomes originais (por exemplo `pr_1961_2025_BR-DWGD_monthly_v_3.2.4.nc`). Nessas grades, `pr` é o total mensal (mm/mês), `Tmax` e `Tmin` são médias mensais (°C) e `ETo` é a média diária do mês (mm/dia). Os scripts multiplicam a ETo pelo número de dias de cada mês.

## Método, resumido

1. **Variáveis.** Tmed = (Tmax + Tmin) / 2; P = precipitação; ETP = ETo de Penman-Monteith (FAO-56) do próprio BR-DWGD.
2. **BHC.** Thornthwaite e Mather (1955), CAD = 100 mm, calculado em cada pixel de 0,1° com a função `balanco_hidrico_climatologico_grade` do pacote [`agrometeorologiapy`](https://github.com/fcoliveira-utfpr/agrometeorologiapy), com armazenamento cíclico. São feitos dois cálculos:
   - um BHC sobre a normal mensal de P e ETP, que dá o déficit da normal climatológica;
   - um BHC para cada ano de 1991 a 2020, que dá a série anual usada nas tendências.
3. **Agregação municipal.** Média dos pixels que intersectam cada município, ponderada pela fração de área do pixel dentro do polígono (`exactextract`). A agregação é feita depois do BHC. Fernando de Noronha (PE) e Bombinhas (SC) não têm pixel válido e recebem o valor do pixel mais próximo. As lagoas dos Patos e Mirim (códigos 4300001 e 4300002) são excluídas.
4. **Normais e caracterização.** Médias e desvios padrão por bioma e por UF, escore z entre grupos e escore z de cada município em relação ao seu bioma (anomalias intrabioma).
5. **Robustez.** Diferença percentual das médias por bioma após excluir os municípios interbioma.
6. **Tendências.** Teste de Mann-Kendall e declividade de Sen (`pymannkendall`), p < 0,05, nas escalas nacional, de bioma, de UF e de município.

As equações e a descrição completa estão na seção Material e Métodos do artigo.

## Como reproduzir

Os scripts foram executados com Python 3.13 e as versões listadas em `requirements.txt`.

```bash
pip install -r requirements.txt

cd code
python 01_limites.py           # baixa limites e tabelas do IBGE (alguns minutos)
python 02_xavier_municipios.py # BHC por pixel e agregação municipal (cerca de 1 min)
python 03_analises.py          # normais, robustez e tendências
python 04_figuras.py           # Figuras 2 a 10 e S1 a S9
python 05_mapa_biomas.py       # Figura 1
```

Cada script lê as saídas do anterior. Como `dados/` e `resultados/` já estão no repositório, é possível rodar só `03_analises.py` ou `04_figuras.py` sem baixar as grades do Xavier.

## Resultados (pasta `resultados/`)

| Arquivo | Conteúdo |
|:---|:---|
| `normais_municipios.csv` | normais 1991 a 2020 de cada município (Tmed, P, ETP, DEF, ETR, EXC), bioma, UF, coordenadas e escore z intrabioma |
| `extremos_anomalias_municipios.csv` | cinco maiores e menores valores do país e cinco maiores anomalias intrabioma, por variável |
| `serie_anual_brasil.csv`, `series_anuais_bioma.csv`, `series_anuais_uf.csv` | séries anuais (média dos municípios) |
| `tendencias_brasil.csv`, `tendencias_bioma.csv`, `tendencias_uf.csv` | Mann-Kendall e Sen por escala (tendência, p, τ, Q, variação em 30 anos) |
| `tendencias_municipios.csv` | Mann-Kendall e Sen para cada município e variável |
| `tendencias_municipios_resumo.csv` | porcentagem de municípios com tendência significativa por bioma |
| `resultados_climas_brasil_xavier.xlsx` | todas as tabelas anteriores em abas, com as estatísticas por bioma e UF e a análise de robustez |

Unidades: Tmed em °C; P, ETP e DEF em mm/ano nas normais e séries anuais; declividade de Sen em unidade/ano.

Em `dados/processados/` ficam as séries municipais mensais (`municipios_mensal.parquet`, com ETR e excedente hídrico), as anuais (`municipios_anual.parquet`) e o BHC da normal (`municipios_normal_bhc.parquet`).

## Figuras

**Artigo** (`figuras/`)

| Figura | Arquivo | Conteúdo |
|:---:|:---|:---|
| 1 | `fig01_mapa_biomas.png` | biomas continentais brasileiros |
| 2 | `fig02_boxplot_bioma.png` | distribuição das normais municipais por bioma |
| 3 | `fig03_normais_municipios_extremos.png` | normais municipais com extremos e anomalias intrabioma |
| 4 | `fig04_heatmap_uf.png` | perfil climático padronizado por UF |
| 5 | `fig05_tmed_bioma_uf.png` | Tmed por combinação de bioma e UF |
| 6 | `fig06_heatmap_ano_mes.png` | médias nacionais mensais de cada ano |
| 7 | `fig07_tendencia_nacional.png` | séries e tendências nacionais |
| 8 | `fig08_series_bioma.png` | séries anuais e tendências por bioma |
| 9 | `fig09_tendencia_uf.png` | declividade de Sen por UF |
| 10 | `fig10_tendencia_municipios.png` | declividade de Sen por município (apenas p < 0,05) |

**Material Suplementar** (`figuras/suplementar/`)

| Figura | Arquivo | Conteúdo |
|:---:|:---|:---|
| S1 | `figS01_heatmap_bioma.png` | perfil climático padronizado por bioma |
| S2 | `figS02_mapa_normais_bioma.png` | normais médias por bioma (mapa) |
| S3 | `figS03_mapa_normais_uf.png` | normais médias por UF (mapa) |
| S4 | `figS04_ciclo_sazonal.png` | ciclo sazonal médio nacional |
| S5 | `figS05_tendencia_bioma.png` | declividade de Sen por bioma (mapa) |
| S6 a S9 | `figS06_series_uf_Tmed.png` a `figS09_series_uf_deficit.png` | séries anuais por UF de Tmed, P, ETP e DEF |

## Como citar

OLIVEIRA, F. C. Biomas brasileiros em cenário de aquecimento global: tendência dos elementos do balanço hídrico (1991-2020). **Revista Brasileira de Climatologia**, [INSERIR VOLUME, PÁGINAS E DOI APÓS A PUBLICAÇÃO].

Dados climáticos: XAVIER, A. C.; SCANLON, B. R.; KING, C. W.; ALVES, A. I. New improved Brazilian daily weather gridded data (1961-2020). **International Journal of Climatology**, v. 42, n. 16, p. 8390-8404, 2022. DOI: 10.1002/joc.7731.

## Licença

- Código (`code/`): licença MIT, ver [`LICENSE`](LICENSE).
- Dados processados, tabelas de resultados e figuras: Creative Commons Atribuição 4.0 Internacional (CC BY 4.0), ver [`LICENSE-DADOS.md`](LICENSE-DADOS.md).

Os dados de origem (BR-DWGD, IBGE e Natural Earth) seguem as licenças de suas fontes.

## Contato

Fabricio C. de Oliveira, UTFPR, Campus Santa Helena. Dúvidas e sugestões pelas *issues* deste repositório.

"""Carga da base tratada e montagem das séries mensais usadas nos modelos."""
import pandas as pd

from src import config


def carregar_base(caminho=config.BASE_GHG):
    """Lê o parquet local; se ele não existir, baixa do GitHub."""
    fonte = caminho if caminho.exists() else config.URL_BASE_GHG
    return pd.read_parquet(fonte)


def series_mensais(df=None):
    """4 séries mensais (kt CO2e/mês): CO2 fóssil, CO2 de biomassa, CH4 e N2O. Forma 660 × 4."""
    df = carregar_base() if df is None else df
    serie = df["substancia"].map(config.SERIE_DA_SUBSTANCIA)
    s = (df.assign(serie=serie).groupby(["data", "serie"])["emissao_co2e"].sum()
           .unstack("serie")[config.SERIES].sort_index())
    s.columns.name = None
    s.index = pd.DatetimeIndex(s.index, freq="MS")
    return s


def series_por_setor(df=None):
    """Séries mensais por setor IPCC no escopo da NDC (CO2 fóssil + CH4 + N2O). Forma 660 × 35."""
    df = carregar_base() if df is None else df
    base = df[df["substancia"].isin(config.SUBSTANCIAS_NDC)]
    s = (base.groupby(["data", "codigo_ipcc"])["emissao_co2e"].sum()
             .unstack("codigo_ipcc", fill_value=0.0).sort_index())
    s.columns.name = None
    s.index = pd.DatetimeIndex(s.index, freq="MS")
    return s

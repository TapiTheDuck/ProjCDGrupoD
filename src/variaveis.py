"""Variáveis explicativas: tempo, mês, interação e origem da emissão."""
import numpy as np
import pandas as pd

from src import config
from src.dados.carregar import carregar_base


def tempo_em_decadas(idx):
    """t = décadas desde jan/1970 (jan/1970 = 0; jan/1980 = 1)."""
    return np.asarray(((idx.year - 1970) * 12 + (idx.month - 1)) / 120, dtype=float)


def sazonalidade(idx, saz="dummies", K=0):
    """Dummies de fevereiro a dezembro (janeiro = referência) ou K pares de Fourier."""
    mes = np.asarray(idx.month)
    if saz == "dummies":
        return pd.DataFrame({f"m{m}": (mes == m).astype(float) for m in range(2, 13)}, index=idx)
    S = pd.DataFrame(index=idx)
    for k in range(1, int(K) + 1):
        S[f"s{k}"] = np.sin(2 * np.pi * k * mes / 12)
        S[f"c{k}"] = np.cos(2 * np.pi * k * mes / 12)
    return S


def matriz_tempo_mes(idx, grau=1, inter=False, saz="dummies", K=0):
    """Matriz da cópia 1: [t, t²] + sazonalidade [+ sazonalidade × t]."""
    t = tempo_em_decadas(idx)
    X = pd.DataFrame(index=idx)
    if grau >= 1:
        X["t"] = t
    if grau >= 2:
        X["t2"] = t ** 2
    S = sazonalidade(idx, saz, K)
    X = pd.concat([X, S], axis=1)
    if inter and grau >= 1:                       # sazonalidade que muda com o tempo
        for c in S.columns:
            X[f"{c}_x_t"] = S[c] * t
    return X


def emissoes_por_origem(df=None):
    """Por série: tabela mês × origem (código IPCC + tipo fóssil/bio), em kt CO2e/mês."""
    df = carregar_base() if df is None else df
    df = df.assign(serie=df["substancia"].map(config.SERIE_DA_SUBSTANCIA),
                   origem=df["codigo_ipcc"] + "_" + df["tipo"])
    longo = {}
    for nome in config.SERIES:
        W = (df[df["serie"] == nome].groupby(["data", "origem"])["emissao_co2e"].sum()
               .unstack("origem", fill_value=0.0).sort_index())
        W.columns.name = None
        W.index = pd.DatetimeIndex(W.index, freq="MS")
        longo[nome] = W
    return longo


def matriz_origem(idx, origens):
    """Matriz das cópias 2 e 3, uma linha por mês × origem: t, mês, origem e t × origem."""
    n = len(origens)
    idx_l = idx.repeat(n)                         # cada mês repetido para cada origem
    org = np.tile(origens, len(idx))
    t = ((idx_l.year - 1970) * 12 + (idx_l.month - 1)) / 120
    X = pd.DataFrame({"t": t}, index=pd.MultiIndex.from_arrays([idx_l, org], names=["data", "origem"]))
    for m in range(2, 13):
        X[f"m{m}"] = (idx_l.month == m).astype(float)
    for o in origens[1:]:                         # a 1ª origem é a referência
        d = (org == o).astype(float)
        X[f"org_{o}"] = d
        X[f"t_x_{o}"] = d * t
    return X

"""Divisões temporais: validação cruzada, teste, projeção e robustez.

Toda função recebe `prever(idx_treino, idx_alvo) -> pd.Series`, então serve para qualquer modelo.
"""
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

from src import config
from src.avaliacao.metricas import mape

ORIGENS_ROBUSTEZ = list(range(2008, config.CORTE + 1, 2))   # fim do treino: 2008, 2010, ..., 2018


def divisor_cv():
    """3 folds de 72 meses dentro de 1970–2018: validam 2001–06, 2007–12 e 2013–18."""
    return TimeSeriesSplit(n_splits=config.N_FOLDS, test_size=config.HORIZONTE)


def indices_cv(idx):
    return idx[idx.year <= config.CORTE]


def folds(idx):
    """Lista de (idx_treino, idx_validação) da validação cruzada."""
    idx_cv = indices_cv(idx)
    return [(idx_cv[tr], idx_cv[va]) for tr, va in divisor_cv().split(idx_cv)]


def mape_folds(y, prever):
    """MAPE de cada fold (o teste 2019–2024 fica intocado)."""
    return [mape(y.loc[va], prever(tr, va)) for tr, va in folds(y.index)]


def divisao_teste(idx):
    """Treino até 2018, teste 2019–2024."""
    return idx[idx.year <= config.CORTE], idx[idx.year > config.CORTE]


def indice_futuro():
    """Meses de 2025 a 2030."""
    return pd.date_range(f"{config.ANO_FINAL + 1}-01-01", f"{config.ANO_PROJECAO}-12-01", freq="MS")


def mape_cortes(y, prever, origens=ORIGENS_ROBUSTEZ):
    """Robustez: MAPE dos 72 meses seguintes a cada fim de treino."""
    out = {}
    for fim in origens:
        tr = y.index[y.index.year <= fim]
        te = y.index[y.index.year > fim][:config.HORIZONTE]
        out[fim] = mape(y.loc[te], prever(tr, te))
    return out

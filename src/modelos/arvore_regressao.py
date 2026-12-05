"""Árvore de regressão (DecisionTreeRegressor) com t + mês."""
import itertools

from sklearn.tree import DecisionTreeRegressor

from src import config
from src.modelos.selecao import ajustar_prever_pipeline, montar_pipeline

NOME = "Árvore de Regressão"
PREFIXO = "AR"
HIPERPARAMETROS = ["max_depth", "min_samples_split", "min_samples_leaf", "ccp_alpha"]
GRADE = [dict(max_depth=d, min_samples_split=s, min_samples_leaf=l, ccp_alpha=a)
         for d, s, l, a in itertools.product([3, 5, 7, 10], [2, 10], [2, 5], [0.0, 0.01])]   # 32


def criar_modelo(hp):
    return DecisionTreeRegressor(random_state=config.SEMENTE, **hp)


def estimador_rfe():
    """Estimador que o RFE usa para ranquear as variáveis."""
    return DecisionTreeRegressor(max_depth=5, random_state=config.SEMENTE)


def ajustar_prever(y, idx_tr, idx_te, cfg):
    """cfg: hiperparâmetros + 'Seleção' e 'k'. Devolve (previsão, pipeline, variáveis)."""
    hp = {h: cfg[h] for h in HIPERPARAMETROS}
    pipe = montar_pipeline(criar_modelo(hp), cfg["Seleção"], cfg["k"], estimador_rfe())
    return ajustar_prever_pipeline(y, idx_tr, idx_te, pipe)

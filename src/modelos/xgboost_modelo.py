"""XGBoost (XGBRegressor) com t + mês."""
import itertools

from xgboost import XGBRegressor

from src import config
from src.modelos.selecao import ajustar_prever_pipeline, montar_pipeline

NOME = "XGBoost"
PREFIXO = "XGB"
HIPERPARAMETROS = ["n_estimators", "max_depth", "learning_rate"]
FIXOS = dict(subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0)
GRADE = [dict(n_estimators=n, max_depth=d, learning_rate=lr)
         for n, d, lr in itertools.product([100, 200, 300], [3, 5], [0.05, 0.1])]   # 12


def criar_modelo(hp):
    return XGBRegressor(random_state=config.SEMENTE, n_jobs=-1, tree_method="hist", **FIXOS, **hp)


def estimador_rfe():
    return XGBRegressor(n_estimators=50, max_depth=3, random_state=config.SEMENTE, n_jobs=-1,
                        tree_method="hist")


def ajustar_prever(y, idx_tr, idx_te, cfg):
    hp = {h: cfg[h] for h in HIPERPARAMETROS}
    pipe = montar_pipeline(criar_modelo(hp), cfg["Seleção"], cfg["k"], estimador_rfe())
    return ajustar_prever_pipeline(y, idx_tr, idx_te, pipe)

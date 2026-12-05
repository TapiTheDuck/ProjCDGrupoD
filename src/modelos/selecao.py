"""Pipeline comum da árvore e do XGBoost: t + 11 meses, seleção opcional e modelo."""
import warnings

import pandas as pd
from sklearn.feature_selection import RFE, SelectKBest, f_regression
from sklearn.pipeline import Pipeline

from src.variaveis import matriz_tempo_mes

# (método, k): Nenhuma usa as 12 candidatas
SELECOES = [("Nenhuma", 12), ("SelectKBest", 6), ("SelectKBest", 9), ("RFE", 6), ("RFE", 9)]


def montar_pipeline(modelo, metodo="Nenhuma", k=12, estimador_rfe=None):
    passos = []
    if metodo == "SelectKBest":
        passos.append(("sel", SelectKBest(f_regression, k=int(k))))
    elif metodo == "RFE":
        passos.append(("sel", RFE(estimador_rfe, n_features_to_select=int(k))))
    passos.append(("modelo", modelo))
    return Pipeline(passos)


def ajustar_prever_pipeline(y, idx_tr, idx_te, pipe):
    """Ajusta o pipeline em idx_tr e prevê idx_te. Devolve (previsão, pipeline, variáveis usadas)."""
    X_tr, X_te = matriz_tempo_mes(idx_tr), matriz_tempo_mes(idx_te)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pipe.fit(X_tr, y.loc[idx_tr])
    cols = X_tr.columns[pipe.named_steps["sel"].get_support()] if "sel" in pipe.named_steps else X_tr.columns
    return pd.Series(pipe.predict(X_te), index=idx_te), pipe, list(cols)


def importancias(pipe, cols):
    """Importância das 12 candidatas (0 para as descartadas pela seleção)."""
    todas = ["t"] + [f"m{m}" for m in range(2, 13)]
    s = pd.Series(0.0, index=todas)
    s[cols] = pipe.named_steps["modelo"].feature_importances_
    return s

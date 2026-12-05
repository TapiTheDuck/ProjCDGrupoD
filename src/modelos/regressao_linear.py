"""Regressão linear: cenários de tendência (cópia 1), SelectKBest (cópia 2) e RFE (cópia 3)."""
import warnings

import numpy as np
import pandas as pd
from sklearn.feature_selection import RFE, SelectKBest, f_regression
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src import config
from src.variaveis import matriz_origem, matriz_tempo_mes

CENARIOS = {"A": "A) Tendência de longo prazo",
            "B": "B) Tendência recente",
            "C": "C) Estabilização (sem tendência)"}
JANELAS = [5, 10, 15]              # anos usados no ajuste dos cenários B e C
KS = [5, 10, 20, 40, "all"]        # nº de variáveis mantidas (cópias 2 e 3)
JANELAS_SELECAO = [None, 10]       # janelas das cópias 2 e 3 (None = toda a série)


def _janela(idx_tr, janela):
    """Mantém só os últimos `janela` anos do treino."""
    return idx_tr[-int(janela) * 12:] if janela else idx_tr


# ---------- Cópia 1: tempo + mês ----------
def experimentos_copia1():
    """11 combinações por série (A: 2, B: 6, C: 3) → 44 experimentos."""
    exps = []
    for nome in config.SERIES:
        exps.append((nome, "A", dict(grau=1, janela=None, inter=False)))
        exps.append((nome, "A", dict(grau=1, janela=None, inter=True)))
        for j in JANELAS:
            exps.append((nome, "B", dict(grau=1, janela=j, inter=False)))
            exps.append((nome, "B", dict(grau=1, janela=j, inter=True)))
            exps.append((nome, "C", dict(grau=0, janela=j, inter=False)))  # sem tendência: sem interação
    return exps


def ajustar_prever(y, idx_tr, idx_te, spec):
    """Ajusta no treino (opcionalmente só na janela) e prevê `idx_te`.

    spec: grau (0, 1, 2), janela (anos ou None), inter (bool); opcionais log, saz, K.
    """
    idx_tr = _janela(idx_tr, spec.get("janela"))
    args = dict(grau=spec["grau"], inter=spec["inter"], saz=spec.get("saz", "dummies"), K=spec.get("K", 0))
    X_tr, X_te = matriz_tempo_mes(idx_tr, **args), matriz_tempo_mes(idx_te, **args)
    y_tr = y.loc[idx_tr]
    if spec.get("log"):
        modelo = LinearRegression().fit(X_tr, np.log(y_tr))
        correcao = np.mean(np.exp(np.log(y_tr) - modelo.predict(X_tr)))   # viés ao voltar do log
        prev = np.exp(modelo.predict(X_te)) * correcao
    else:
        modelo = LinearRegression().fit(X_tr, y_tr)
        prev = modelo.predict(X_te)
    return pd.Series(prev, index=idx_te), modelo


def spec_da_linha(linha):
    """Converte uma linha do plano (cópia 1) na especificação de `ajustar_prever`."""
    jan = linha["Janela (anos)"]
    return dict(grau=int(linha["Grau_tendência"]),
                janela=None if jan == "toda" else int(jan),
                inter=linha["Interação"] == "sim")


def descricao_variaveis(spec):
    partes = ["t"] if spec["grau"] >= 1 else []
    partes.append("mês")
    if spec["inter"] and spec["grau"] >= 1:
        partes.append("t×mês")
    return " + ".join(partes)


# ---------- Cópias 2 e 3: origem da emissão + seleção de variáveis ----------
def _dados_origem(W, idx_tr, idx_te, janela):
    idx_tr = _janela(idx_tr, janela)
    origens = W.columns.to_numpy()
    X_tr, X_te = matriz_origem(idx_tr, origens), matriz_origem(idx_te, origens)
    y_tr = W.loc[idx_tr].stack().reindex(X_tr.index)
    return X_tr, X_te, y_tr


def _total_mensal(pipe, X_te, idx_te):
    """Soma as previsões das origens para obter o total do mês."""
    prev = pd.Series(pipe.predict(X_te), index=X_te.index).groupby(level="data").sum()
    return prev.reindex(idx_te)


def ajustar_prever_selectkbest(W, idx_tr, idx_te, spec):
    """Cópia 2. W = tabela mês × origem da série; spec: k, janela. Devolve (previsão, pipeline)."""
    X_tr, X_te, y_tr = _dados_origem(W, idx_tr, idx_te, spec.get("janela"))
    k = "all" if spec["k"] == "all" else min(int(spec["k"]), X_tr.shape[1])
    pipe = Pipeline([("sel", SelectKBest(f_regression, k=k)),   # seletor ajustado só no treino
                     ("reg", LinearRegression())])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")                         # colunas constantes na janela
        pipe.fit(X_tr, y_tr)
    return _total_mensal(pipe, X_te, idx_te), pipe


def ajustar_prever_rfe(W, idx_tr, idx_te, spec):
    """Cópia 3. Padroniza, elimina 20% das variáveis por rodada (RFE) e ajusta.

    Devolve (previsão, pipeline, variáveis selecionadas).
    """
    X_tr, X_te, y_tr = _dados_origem(W, idx_tr, idx_te, spec.get("janela"))
    k = X_tr.shape[1] if spec["k"] == "all" else min(int(spec["k"]), X_tr.shape[1])
    pipe = Pipeline([("escala", StandardScaler()),
                     ("rfe", RFE(LinearRegression(), n_features_to_select=k, step=0.2)),
                     ("reg", LinearRegression())])
    pipe.fit(X_tr, y_tr)
    selecionadas = X_tr.columns[pipe.named_steps["rfe"].support_].tolist()
    return _total_mensal(pipe, X_te, idx_te), pipe, selecionadas


def contar_variaveis(selecionadas):
    """Quantas das selecionadas são tendência, mês e origem."""
    return {"Tem_t": "t" in selecionadas,
            "Nº_meses": sum(s.startswith("m") for s in selecionadas),
            "Nº_origem": sum(s.startswith(("org_", "t_x_")) for s in selecionadas)}

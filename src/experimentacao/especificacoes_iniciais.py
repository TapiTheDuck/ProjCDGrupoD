"""Exploração inicial: 32 especificações de regressão linear em validação expansiva.

Serviu para fixar a forma do modelo (nível, reta, dummies de mês) e testar a interação t×mês.
Uso: python -m src.experimentacao.especificacoes_iniciais
"""
import itertools

import pandas as pd

from src import config
from src.avaliacao.metricas import metricas
from src.dados.carregar import series_mensais
from src.modelos.regressao_linear import ajustar_prever

FIM_TREINO = list(range(1988, 2013, 4))   # origens da validação expansiva (1988, 1992, ..., 2012)

GRADE = [dict(log=l, grau=g, saz=s, K=k, inter=i, janela=None)
         for l, g, (s, k), i in itertools.product(
             [False, True], [1, 2],
             [("dummies", 0), ("fourier", 2), ("fourier", 3), ("fourier", 4)],
             [False, True])]
SPEC_BASE = dict(log=False, grau=1, saz="dummies", K=0, inter=False, janela=None)   # tempo + mês


def nome_spec(s):
    saz = "dummies de mês" if s["saz"] == "dummies" else f"Fourier K={s['K']}"
    return (f"{'log' if s['log'] else 'nível'} | tendência grau {s['grau']} | {saz} | "
            f"{'com' if s['inter'] else 'sem'} interação t×sazonalidade")


def validar_expansiva(y, spec):
    """Junta as previsões de 72 meses após cada origem de FIM_TREINO."""
    reais, prevs = [], []
    for fim in FIM_TREINO:
        tr = y.index[y.index.year <= fim]
        te = y.index[y.index.year > fim][:config.HORIZONTE]
        prevs.append(ajustar_prever(y, tr, te, spec)[0])
        reais.append(y.loc[te])
    return pd.concat(reais), pd.concat(prevs)


def ranking_especificacoes(series):
    """MAE, RMSE e MAPE das 32 especificações em cada série (só dados até 2018)."""
    linhas = []
    for nome in config.SERIES:
        y = series[nome][series.index.year <= config.CORTE]
        for spec in GRADE:
            mae, rmse, mape = metricas(*validar_expansiva(y, spec))
            linhas.append({"Série": nome, **{k: spec[k] for k in ["log", "grau", "saz", "K", "inter"]},
                           "Especificação": nome_spec(spec), "MAE": mae, "RMSE": rmse, "MAPE (%)": mape})
    r = pd.DataFrame(linhas).sort_values(["Série", "MAPE (%)"], key=lambda c: c.map(
        {n: i for i, n in enumerate(config.SERIES)}) if c.name == "Série" else c)
    r["Posição"] = r.groupby("Série").cumcount() + 1
    return r.reset_index(drop=True)


def ganho_interacao(ranking):
    """MAPE com e sem interação, mantendo nível, reta e dummies de mês."""
    base = ranking[(~ranking["log"]) & (ranking["grau"] == 1) & (ranking["saz"] == "dummies")]
    tab = base.pivot(index="Série", columns="inter", values="MAPE (%)").loc[config.SERIES]
    tab.columns = ["sem", "com"]
    tab["ganho_%"] = (tab["sem"] - tab["com"]) / tab["sem"] * 100
    return tab


def main():
    series = series_mensais()
    ranking = ranking_especificacoes(series)
    inter = ganho_interacao(ranking)
    config.TABELAS.mkdir(parents=True, exist_ok=True)
    ranking.to_csv(config.TABELAS / "rl_especificacoes_iniciais.csv", index=False)
    inter.to_csv(config.TABELAS / "rl_ganho_interacao.csv")
    for nome in config.SERIES:
        r = ranking[ranking["Série"] == nome]
        pos = r.loc[r["Especificação"] == nome_spec(SPEC_BASE), "Posição"].item()
        print(f"\n{config.TITULOS[nome]}: melhores especificações (MAPE da validação expansiva)")
        print(r[["Especificação", "MAPE (%)"]].head(5).round(2).to_string(index=False))
        print(f"Especificação base (tempo + mês): {pos}º lugar")
    print("\nMAPE (%) com e sem interação t×mês:")
    print(inter.round(2).to_string())


if __name__ == "__main__":
    main()

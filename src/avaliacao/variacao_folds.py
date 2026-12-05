"""Sensibilidade ao número de folds da validação cruzada (3, 5 e 7 folds de 72 meses).

Recalcula o MAPE_CV dos 44 experimentos da regressão linear (cópia 1) e dos 12 modelos escolhidos
(3 algoritmos × 4 séries) e verifica se a escolha muda.
Uso: python -m src.avaliacao.variacao_folds
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import TimeSeriesSplit

from src import config
from src.avaliacao.comparacao import MODELOS, escolhidos
from src.avaliacao.metricas import mape
from src.dados.carregar import series_mensais
from src.modelos import regressao_linear as rl

N_FOLDS = [3, 5, 7]   # 7 × 72 meses é o máximo que cabe em 1970–2018 deixando 7 anos no 1º treino


def mape_cv_k(y, prever, k):
    idx = y.index[y.index.year <= config.CORTE]
    tscv = TimeSeriesSplit(n_splits=k, test_size=config.HORIZONTE)
    return np.mean([mape(y.loc[idx[va]], prever(idx[tr], idx[va])) for tr, va in tscv.split(idx)])


def main():
    series = series_mensais()
    plano = pd.read_csv(config.TABELAS / "plano_rl_copia1.csv")

    # 1. Regressão linear: os 44 experimentos com cada número de folds
    linhas = []
    for (nome, cen, spec), id_ in zip(rl.experimentos_copia1(), plano["ID"]):
        y = series[nome]
        prever = lambda a, b, y=y, spec=spec: rl.ajustar_prever(y, a, b, spec)[0]
        linhas.append({"ID": id_, "Série": nome, **{f"MAPE_CV_{k}folds": mape_cv_k(y, prever, k) for k in N_FOLDS}})
    rl_k = pd.DataFrame(linhas)
    escolha = pd.DataFrame({f"{k} folds": rl_k.loc[rl_k.groupby("Série")[f"MAPE_CV_{k}folds"].idxmin()]
                           .set_index("Série")["ID"] for k in N_FOLDS}).loc[config.SERIES]

    # 2. Os 12 modelos escolhidos (comparação entre algoritmos)
    esc = escolhidos()
    linhas = []
    for nome in config.SERIES:
        y = series[nome]
        for alg in MODELOS:
            linha, prever = esc[(nome, alg)]
            linhas.append({"Série": config.TITULOS[nome], "Algoritmo": alg, "ID": linha["ID"],
                           **{f"MAPE_CV {k} folds": mape_cv_k(y, lambda a, b: prever(y, a, b), k) for k in N_FOLDS}})
    alg_k = pd.DataFrame(linhas)

    rl_k.to_csv(config.TABELAS / "folds_rl_44_experimentos.csv", index=False)
    escolha.rename(index=config.TITULOS).to_csv(config.TABELAS / "folds_rl_escolhido.csv")
    alg_k.to_csv(config.TABELAS / "folds_algoritmos.csv", index=False)

    print("Escolhido da regressão linear com cada número de folds:")
    print(escolha.rename(index=config.TITULOS).to_string())
    print("\nMAPE_CV (%) dos modelos escolhidos:")
    print(alg_k.round(2).to_string(index=False))
    venc = {k: alg_k.loc[alg_k.groupby("Série")[f"MAPE_CV {k} folds"].idxmin(), "Algoritmo"].tolist() for k in N_FOLDS}
    print("\nMelhor algoritmo por série:", venc)


if __name__ == "__main__":
    main()

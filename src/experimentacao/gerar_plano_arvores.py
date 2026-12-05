"""Plano de experimentação da árvore de regressão e do XGBoost.

Mesmo protocolo da regressão linear: candidatas t + 11 meses; seleção Nenhuma, SelectKBest ou RFE
(k = 6 ou 9); 3 folds; teste 2019–2024; projeção 2030.
Uso: python -m src.experimentacao.gerar_plano_arvores   (árvore ~1 min, XGBoost alguns minutos)
"""
import sys

import pandas as pd

from src import config
from src.avaliacao.validacao_cruzada import divisao_teste
from src.dados.carregar import series_mensais
from src.experimentacao.gerar_plano import avaliar, marcar_escolhido
from src.experimentacao.planilha import aba, legenda
from src.modelos import arvore_regressao, xgboost_modelo
from src.modelos.selecao import SELECOES
from openpyxl import Workbook

MODULOS = {"arvore": arvore_regressao, "xgboost": xgboost_modelo}
ARQUIVOS = {"arvore": "Plano_Experimentacao_Arvore_Regressao.xlsx", "xgboost": "Plano_Experimentacao_XGBoost.xlsx"}


def plano_modelo(series, mod):
    linhas = []
    for nome in config.SERIES:
        y = series[nome]
        for metodo, k in SELECOES:
            for hp in mod.GRADE:
                cfg = {"Seleção": metodo, "k": k, **hp}
                res = avaliar(y, lambda tr, te: mod.ajustar_prever(y, tr, te, cfg)[0])
                sel = mod.ajustar_prever(y, *divisao_teste(y.index), cfg)[2]
                linhas.append({"Série": nome, **cfg, "Nº_variáveis": len(sel),
                               "Variáveis_selecionadas": ", ".join(sel), **res})
        print(f"  {mod.NOME}: {config.TITULOS[nome]} concluída")
    plano = pd.DataFrame(linhas)
    plano.insert(0, "ID", [f"{mod.PREFIXO}-{i:03d}" for i in range(1, len(plano) + 1)])
    plano["Melhor_da_seleção"] = False                    # melhor de cada (série, seleção, k)
    plano.loc[plano.groupby(["Série", "Seleção", "k"])["MAPE_CV"].idxmin(), "Melhor_da_seleção"] = True
    return marcar_escolhido(plano)                       # melhor da série: vai para a comparação


TEXTO = [
    ("TÉCNICAS", "Árvore de regressão (DecisionTreeRegressor) e XGBoost (XGBRegressor), ajustados em cada série."),
    ("VARIÁVEIS", "Candidatas: t (décadas desde jan/1970) + 11 dummies de mês. Seleção: Nenhuma (12), "
                  "SelectKBest (f_regression) ou RFE com k = 6 ou 9, dentro do Pipeline."),
    ("ÁRVORE", "max_depth 3/5/7/10 × min_samples_split 2/10 × min_samples_leaf 2/5 × ccp_alpha 0/0,01 = 32. "
               "RFE ranqueia com uma árvore de profundidade 5."),
    ("XGBOOST", "n_estimators 100/200/300 × max_depth 3/5 × learning_rate 0,05/0,1 = 12; fixos: subsample 0,8, "
                "colsample_bytree 0,8, reg_lambda 1. RFE ranqueia com XGBoost de 50 árvores."),
    ("VALIDAÇÃO", "Mesmos 3 folds, teste e projeção da regressão linear."),
    ("Linhas amarelas", "Escolhido pela validação cruzada em cada série (vai para a comparação)."),
]


def main(quais=("arvore", "xgboost")):
    series = series_mensais()
    config.TABELAS.mkdir(parents=True, exist_ok=True)
    for chave in quais:
        mod = MODULOS[chave]
        print(f"{mod.NOME}...")
        plano = plano_modelo(series, mod)
        plano.to_csv(config.TABELAS / f"plano_{chave}.csv", index=False)
        wb = Workbook()
        legenda(wb.active, f"Plano de experimentação — {mod.NOME} (Grupo D)", TEXTO)
        aba(wb, mod.NOME, plano, destacar=plano["Escolhido_CV"])
        arq = config.PLANO_EXPERIMENTACAO / ARQUIVOS[chave]
        wb.save(arq)
        print(plano[plano["Escolhido_CV"]][["ID", "Série", "Seleção", "k", "MAPE_CV", "MAPE (%)",
                                            "Emissão_2030 (Mt)"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1:] or ("arvore", "xgboost"))

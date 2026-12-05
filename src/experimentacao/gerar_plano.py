"""Plano de experimentação da regressão linear: 124 experimentos em 3 cópias.

Cópia 1: tempo + mês (cenários A/B/C, janela, interação) — 44 experimentos.
Cópia 2: + origem da emissão, com SelectKBest — 40 experimentos.
Cópia 3: + origem da emissão, com RFE — 40 experimentos.
Uso: python -m src.experimentacao.gerar_plano   (cerca de 1 minuto)
"""
import numpy as np
import pandas as pd

from src import config
from src.avaliacao.metricas import metricas, r2
from src.avaliacao.validacao_cruzada import (ORIGENS_ROBUSTEZ, divisao_teste, indice_futuro,
                                             mape_cortes, mape_folds)
from src.dados.carregar import carregar_base, series_mensais
from src.experimentacao.planilha import salvar_planilha
from src.modelos import regressao_linear as rl
from src.variaveis import emissoes_por_origem, matriz_origem, matriz_tempo_mes

ARQUIVO_XLSX = config.PLANO_EXPERIMENTACAO / "Plano_Experimentacao_Regressao_Linear.xlsx"


def avaliar(y, prever):
    """CV (3 folds), teste 2019–2024 e projeção 2030 de um experimento."""
    folds = mape_folds(y, prever)
    tr, te = divisao_teste(y.index)
    prev = prever(tr, te)
    mae, rmse, mape = metricas(y.loc[te], prev)
    fut = prever(y.index, indice_futuro())
    total30, total24 = fut.loc["2030"].sum(), y.loc["2024"].sum()
    return {"MAPE_fold1": folds[0], "MAPE_fold2": folds[1], "MAPE_fold3": folds[2],
            "MAPE_CV": np.mean(folds), "MAE": mae, "RMSE": rmse, "MAPE (%)": mape,
            "R2_teste": r2(y.loc[te], prev),
            "Emissão_2030 (Mt)": total30 / 1000, "Var_vs_2024 (%)": (total30 / total24 - 1) * 100}


def marcar_escolhido(plano):
    """Menor MAPE_CV de cada série (escolha sem olhar o teste)."""
    plano["Escolhido_CV"] = False
    plano.loc[plano.groupby("Série")["MAPE_CV"].idxmin(), "Escolhido_CV"] = True
    return plano


# ---------- Cópia 1 ----------
def plano_copia1(series):
    linhas, cortes = [], []
    for i, (nome, cen, spec) in enumerate(rl.experimentos_copia1(), 1):
        y = series[nome]
        prever = lambda tr, te, y=y, spec=spec: rl.ajustar_prever(y, tr, te, spec)[0]
        n = matriz_tempo_mes(y.index[:1], spec["grau"], spec["inter"]).shape[1]
        id_ = f"RL-{i:02d}"
        linhas.append({"ID": id_, "Série": nome, "Cenário": cen, "Grau_tendência": spec["grau"],
                       "Janela (anos)": spec["janela"] or "toda",
                       "Interação": "sim" if spec["inter"] else "não",
                       "Variáveis": rl.descricao_variaveis(spec), "Seleção_de_variáveis": "Nenhuma",
                       "Nº_variáveis": n, "Nº_parâmetros": n + 1, "Fit_intercept": True,
                       **avaliar(y, prever)})
        cortes.append({"ID": id_, "Série": nome, **mape_cortes(y, prever)})
    plano = marcar_escolhido(pd.DataFrame(linhas))

    # Robustez: MAPE médio nos 6 cortes e nº de cortes em que o experimento venceu na série
    rob = pd.DataFrame(cortes)
    vencedores = rob.set_index("ID").groupby("Série")[ORIGENS_ROBUSTEZ].idxmin().stack().value_counts()
    rob["Média"] = rob[ORIGENS_ROBUSTEZ].mean(axis=1)
    plano["MAPE_médio_6_cortes"] = rob["Média"].to_numpy()
    plano["Vitórias"] = plano["ID"].map(vencedores).fillna(0).astype(int)
    assert np.allclose(rob[config.CORTE], plano["MAPE (%)"]), "corte 2018 deve ser o teste"
    return plano, rob


# ---------- Cópias 2 e 3 ----------
def _plano_selecao(series, longo, metodo, prefixo):
    linhas = []
    for nome in config.SERIES:
        y, W = series[nome], longo[nome]
        n_cand = matriz_origem(y.index[:1], W.columns.to_numpy()).shape[1]
        for jan in rl.JANELAS_SELECAO:
            for k in rl.KS:
                spec = dict(k=k, janela=jan)
                if metodo == "SelectKBest":
                    ajustar = lambda tr, te, W=W, spec=spec: rl.ajustar_prever_selectkbest(W, tr, te, spec)
                    rotulo = f"SelectKBest (f_regression, k={k})"
                else:
                    ajustar = lambda tr, te, W=W, spec=spec: rl.ajustar_prever_rfe(W, tr, te, spec)
                    rotulo = "RFE (LinearRegression)"
                res = avaliar(y, lambda tr, te: ajustar(tr, te)[0])
                # variáveis escolhidas no ajuste até 2018
                saida = ajustar(*divisao_teste(y.index))
                sel = (saida[2] if metodo == "RFE"
                       else saida[1].named_steps["sel"].get_feature_names_out().tolist())
                linhas.append({"Série": nome, "k": k, "Janela (anos)": jan or "toda",
                               "Seleção_de_variáveis": rotulo, "Nº_candidatas": n_cand,
                               "Nº_variáveis": len(sel), "Nº_parâmetros": len(sel) + 1,
                               **rl.contar_variaveis(sel), "Fit_intercept": True, **res,
                               "Variáveis_selecionadas": ", ".join(sel)})
    plano = pd.DataFrame(linhas)
    plano.insert(0, "ID", [f"{prefixo}-{i:02d}" for i in range(1, len(plano) + 1)])
    return marcar_escolhido(plano)


def robustez_rfe(series, longo, plano3):
    """6 cortes para o vencedor da CV e para o melhor experimento que de fato elimina variáveis."""
    reduzidos = plano3[plano3["Nº_variáveis"] < plano3["Nº_candidatas"]]
    grupos = {"Vencedor CV": plano3[plano3["Escolhido_CV"]],
              "Melhor reduzido": reduzidos.loc[reduzidos.groupby("Série")["MAPE_CV"].idxmin()]}
    linhas = []
    for tipo, tab in grupos.items():
        for _, r in tab.iterrows():
            spec = dict(k=r["k"], janela=None if r["Janela (anos)"] == "toda" else int(r["Janela (anos)"]))
            W = longo[r["Série"]]
            prever = lambda tr, te: rl.ajustar_prever_rfe(W, tr, te, spec)[0]
            linhas.append({"ID": r["ID"], "Série": r["Série"], "Tipo": tipo, "k": r["k"],
                           "Janela (anos)": r["Janela (anos)"], **mape_cortes(series[r["Série"]], prever)})
    rob = pd.DataFrame(linhas)
    rob["Média"] = rob[ORIGENS_ROBUSTEZ].mean(axis=1)
    rob["Máximo"] = rob[ORIGENS_ROBUSTEZ].max(axis=1)
    ordem = {n: i for i, n in enumerate(config.SERIES)}
    return rob.sort_values(["Série", "Tipo"], key=lambda c: c.map(ordem) if c.name == "Série" else c,
                           ascending=[True, False]).reset_index(drop=True)


def comparar_copias(p1, p2, p3):
    """Escolhido pela CV em cada cópia, lado a lado."""
    linhas = []
    for nome in config.SERIES:
        lin = {"Série": nome}
        for rot, p in [("Cópia 1", p1), ("Cópia 2", p2), ("Cópia 3", p3)]:
            r = p[p["Escolhido_CV"] & (p["Série"] == nome)].iloc[0]
            hip = (f"grau {r['Grau_tendência']}, janela {r['Janela (anos)']}, interação {r['Interação']}"
                   if rot == "Cópia 1" else f"k = {r['k']}, janela {r['Janela (anos)']}")
            lin |= {f"{rot}: escolhido": r["ID"], f"{rot}: hiperparâmetros": hip,
                    f"{rot}: MAPE_CV": r["MAPE_CV"], f"{rot}: MAPE teste": r["MAPE (%)"],
                    f"{rot}: 2030 (Mt)": r["Emissão_2030 (Mt)"]}
        linhas.append(lin)
    return pd.DataFrame(linhas)


def main():
    df = carregar_base()
    series, longo = series_mensais(df), emissoes_por_origem(df)

    print("Cópia 1 (tempo + mês)...")
    p1, rob1 = plano_copia1(series)
    print("Cópia 2 (SelectKBest)...")
    p2 = _plano_selecao(series, longo, "SelectKBest", "RL2")
    print("Cópia 3 (RFE)...")
    p3 = _plano_selecao(series, longo, "RFE", "RL3")
    rob3 = robustez_rfe(series, longo, p3)
    comp = comparar_copias(p1, p2, p3)

    config.TABELAS.mkdir(parents=True, exist_ok=True)
    for nome_arq, tab in [("plano_rl_copia1", p1), ("plano_rl_copia2_selectkbest", p2),
                          ("plano_rl_copia3_rfe", p3), ("rl_robustez_6_cortes", rob1),
                          ("rl_robustez_rfe", rob3), ("rl_comparacao_copias", comp)]:
        tab.to_csv(config.TABELAS / f"{nome_arq}.csv", index=False)
    salvar_planilha(ARQUIVO_XLSX, p1, p2, p3, rob1, rob3, comp)

    print("\nEscolhidos pela validação cruzada (cópia 1 = modelo final):")
    print(comp.round(2).T.to_string(header=False))
    print(f"\nTabelas em {config.TABELAS.relative_to(config.RAIZ)}/ e planilha em "
          f"{ARQUIVO_XLSX.relative_to(config.RAIZ)}")


if __name__ == "__main__":
    main()

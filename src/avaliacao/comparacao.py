"""Comparação entre regressão linear, árvore de regressão e XGBoost.

Usa o escolhido pela validação cruzada de cada algoritmo em cada série (tabelas dos planos).
Uso: python -m src.avaliacao.comparacao   (depois de gerar_plano e gerar_plano_arvores)
"""
import numpy as np
import pandas as pd

from src import config
from src.avaliacao.estatistica import holm, ic_mape_bootstrap, wilcoxon_pareado
from src.avaliacao.metricas import mape, metricas, r2
from src.avaliacao.validacao_cruzada import divisao_teste, indice_futuro, mape_folds
from src.dados.carregar import series_mensais
from src.graficos import graficos_comparacao as graf
from src.modelos import arvore_regressao, regressao_linear, xgboost_modelo
from src.modelos.selecao import importancias
from src.variaveis import matriz_tempo_mes

MODELOS = list(config.CORES_MODELOS)
ARVORES = {"Árvore de Regressão": (arvore_regressao, "plano_arvore.csv"),
           "XGBoost": (xgboost_modelo, "plano_xgboost.csv")}


def escolhidos():
    """{(série, algoritmo): (linha do plano, função prever(y, idx_tr, idx_te) -> Series)}."""
    out = {}
    rl = pd.read_csv(config.TABELAS / "plano_rl_copia1.csv")
    for _, r in rl[rl["Escolhido_CV"]].iterrows():
        spec = regressao_linear.spec_da_linha(r)
        out[(r["Série"], "Regressão Linear")] = (
            r, lambda y, a, b, spec=spec: regressao_linear.ajustar_prever(y, a, b, spec)[0])
    for alg, (mod, arq) in ARVORES.items():
        p = pd.read_csv(config.TABELAS / arq)
        for _, r in p[p["Escolhido_CV"]].iterrows():
            out[(r["Série"], alg)] = (r, lambda y, a, b, mod=mod, cfg=r.to_dict(): mod.ajustar_prever(y, a, b, cfg)[0])
    return out


def avaliar_todos(series, esc):
    linhas, prev_teste, proj = [], {}, {}
    for nome in config.SERIES:
        y = series[nome]
        tr, te = divisao_teste(y.index)
        for alg in MODELOS:
            linha, prever = esc[(nome, alg)]
            cv = mape_folds(y, lambda a, b: prever(y, a, b))
            # erro de treino: na regressão com janela, só os anos usados no ajuste
            jan = linha.get("Janela (anos)", "toda")
            idx_aj = tr[-int(jan) * 12:] if alg == "Regressão Linear" and jan != "toda" else tr
            p_te = prever(y, tr, te)
            p_fu = prever(y, y.index, indice_futuro())
            prev_teste[(nome, alg)], proj[(nome, alg)] = p_te, p_fu
            mae, rmse, mape_te = metricas(y.loc[te], p_te)
            linhas.append({"Série": config.TITULOS[nome], "serie": nome, "Algoritmo": alg, "ID": linha["ID"],
                           "MAPE fold 1": cv[0], "MAPE fold 2": cv[1], "MAPE fold 3": cv[2],
                           "MAPE_CV": np.mean(cv), "Desvio entre folds": np.std(cv, ddof=1),
                           "MAPE treino": mape(y.loc[idx_aj], prever(y, tr, idx_aj)),
                           "MAE teste": mae, "RMSE teste": rmse, "MAPE teste": mape_te,
                           "R² teste": r2(y.loc[te], p_te),
                           "2024 real (Mt)": y.loc["2024"].sum() / 1000,
                           "2030 proj. (Mt)": p_fu.loc["2030"].sum() / 1000})
    comp = pd.DataFrame(linhas)
    comp["Var. 2024→2030 (%)"] = (comp["2030 proj. (Mt)"] / comp["2024 real (Mt)"] - 1) * 100
    return comp, prev_teste, proj


def erros_percentuais(series, prev_teste):
    te = divisao_teste(series.index)[1]
    return {k: (np.abs(series.loc[te, k[0]] - p) / series.loc[te, k[0]] * 100).to_numpy()
            for k, p in prev_teste.items()}


def testes_wilcoxon(erro_pct):
    """Regressão linear × cada outro algoritmo, mês a mês, com correção de Holm (8 testes)."""
    linhas = []
    for nome in config.SERIES:
        e_rl = erro_pct[(nome, "Regressão Linear")]
        for outro in MODELOS[1:]:
            e_out = erro_pct[(nome, outro)]
            linhas.append({"Série": config.TITULOS[nome], "Comparação": f"Regressão Linear × {outro}",
                           "Mediana erro RL (%)": np.median(e_rl), "Mediana erro outro (%)": np.median(e_out),
                           "Diferença mediana (RL − outro, p.p.)": np.median(e_rl - e_out),
                           "Meses em que a RL erra menos": int((e_rl < e_out).sum()),
                           "p-valor": wilcoxon_pareado(e_rl, e_out)})
    t = pd.DataFrame(linhas)
    t["p-valor (Holm)"] = holm(t["p-valor"])
    t["Conclusão (5%)"] = np.where(t["p-valor (Holm)"] >= 0.05, "Sem diferença significativa",
                                   np.where(t["Diferença mediana (RL − outro, p.p.)"] < 0,
                                            "Regressão Linear melhor", "Outro algoritmo melhor"))
    return t


def importancia_variaveis(series, esc):
    """Importância de t e dos meses nos modelos de árvore ajustados até 2018."""
    imp = {}
    for alg, (mod, _) in ARVORES.items():
        for nome in config.SERIES:
            y = series[nome]
            _, pipe, cols = mod.ajustar_prever(y, *divisao_teste(y.index), esc[(nome, alg)][0].to_dict())
            imp[(alg, config.TITULOS[nome])] = importancias(pipe, cols)
    return pd.DataFrame(imp)


def teste_extrapolacao(series, esc):
    """Árvores não extrapolam: empurrar t 10 anos para frente não muda a previsão."""
    fut = pd.date_range("2030-01-01", "2030-12-01", freq="MS")
    linhas = []
    for alg, (mod, _) in ARVORES.items():
        for nome in config.SERIES:
            y = series[nome]
            _, pipe, _ = mod.ajustar_prever(y, y.index, fut, esc[(nome, alg)][0].to_dict())
            X = matriz_tempo_mes(fut)
            linhas.append({"Algoritmo": alg, "Série": config.TITULOS[nome],
                           "2030 (Mt)": pipe.predict(X).sum() / 1000,
                           "2030 com t + 10 anos (Mt)": pipe.predict(X.assign(t=X["t"] + 1)).sum() / 1000})
    return pd.DataFrame(linhas)


def residuos_rl(series, prev_teste):
    te = divisao_teste(series.index)[1]
    res = pd.DataFrame({n: (series.loc[te, n] - prev_teste[(n, "Regressão Linear")]) / series.loc[te, n] * 100
                        for n in config.SERIES})
    resumo = pd.DataFrame({
        "Viés médio (%)": res.mean(), "Desvio padrão (%)": res.std(),
        "Meses subestimados (%)": (res > 0).mean() * 100,
        "Meses com |erro| ≤ 5% (%)": (res.abs() <= 5).mean() * 100,
        "Pior mês": [res[c].abs().idxmax().strftime("%Y-%m") for c in res.columns]}).rename(index=config.TITULOS)
    return res, resumo


def main():
    series = series_mensais()
    esc = escolhidos()
    comp, prev_teste, proj = avaliar_todos(series, esc)

    erro_pct = erros_percentuais(series, prev_teste)
    ics = {k: ic_mape_bootstrap(e) for k, e in erro_pct.items()}
    comp["IC95 inf."] = [ics[(s, a)][0] for s, a in zip(comp["serie"], comp["Algoritmo"])]
    comp["IC95 sup."] = [ics[(s, a)][1] for s, a in zip(comp["serie"], comp["Algoritmo"])]

    testes = testes_wilcoxon(erro_pct)
    imp = importancia_variaveis(series, esc)
    extrap = teste_extrapolacao(series, esc)
    res, resumo_res = residuos_rl(series, prev_teste)

    te = divisao_teste(series.index)[1]
    prev = pd.DataFrame({f"{n}|{a}": p for (n, a), p in prev_teste.items()})
    prev.columns = pd.MultiIndex.from_tuples([tuple(c.split("|")) for c in prev.columns], names=["serie", "algoritmo"])
    prev_longo = prev.stack(["serie", "algoritmo"], future_stack=True).rename("previsto").reset_index()
    prev_longo["real"] = [series.loc[d, s] for d, s in zip(prev_longo["data"], prev_longo["serie"])]

    for nome, tab, idx in [("comparacao_metricas", comp, False), ("comparacao_wilcoxon", testes, False),
                           ("comparacao_importancia_variaveis", imp, True),
                           ("comparacao_extrapolacao", extrap, False),
                           ("comparacao_residuos_rl", resumo_res, True),
                           ("comparacao_previsoes_teste", prev_longo, False)]:
        tab.to_csv(config.TABELAS / f"{nome}.csv", index=idx)

    figs = [graf.metricas(comp), graf.projecoes(series, proj), graf.importancia(imp), graf.residuos(res)]

    cols = ["Série", "Algoritmo", "ID", "MAPE_CV", "MAPE teste", "IC95 inf.", "IC95 sup.", "2030 proj. (Mt)"]
    print(comp[cols].round(2).to_string(index=False))
    print("\nWilcoxon (RL × outro):")
    print(testes[["Série", "Comparação", "p-valor (Holm)", "Conclusão (5%)"]].round(4).to_string(index=False))
    print("\nExtrapolação das árvores:")
    print(extrap.round(1).to_string(index=False))
    print("\nFiguras:", ", ".join(f.name for f in figs))


if __name__ == "__main__":
    main()

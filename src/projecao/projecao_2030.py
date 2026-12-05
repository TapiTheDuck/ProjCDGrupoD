"""Projeção final 2025–2030 da regressão linear: central (escolhido pela CV) + faixa entre cenários.

Uso: python -m src.projecao.projecao_2030   (depois de src.experimentacao.gerar_plano)
"""
import pandas as pd

from src import config
from src.avaliacao.validacao_cruzada import indice_futuro
from src.dados.carregar import series_mensais
from src.modelos.regressao_linear import CENARIOS, ajustar_prever, spec_da_linha

ORDEM = list(CENARIOS.values())


def ler_plano():
    p = pd.read_csv(config.TABELAS / "plano_rl_copia1.csv")
    p["Janela (anos)"] = p["Janela (anos)"].astype(str)
    return p


def configuracoes(plano):
    """Para cada série: a melhor linha (MAPE_CV) de cada cenário e o cenário central."""
    melhores = plano.loc[plano.groupby(["Série", "Cenário"])["MAPE_CV"].idxmin()]
    config_ = {n: {CENARIOS[r["Cenário"]]: r for _, r in melhores[melhores["Série"] == n].iterrows()}
               for n in config.SERIES}
    central = {n: CENARIOS[plano.loc[plano["Escolhido_CV"] & (plano["Série"] == n), "Cenário"].item()]
               for n in config.SERIES}
    return config_, central


def projetar(series, config_):
    """Previsão mensal 2025–2030 (kt/mês) de cada cenário, por série."""
    fut = indice_futuro()
    return {n: pd.DataFrame({rot: ajustar_prever(series[n], series.index, fut, spec_da_linha(r))[0]
                             for rot, r in config_[n].items()})[ORDEM] for n in config.SERIES}


def totais_anuais(series, mensal):
    """kt/ano de 2024 (real) a 2030, por cenário."""
    tab = {}
    for n, mat in mensal.items():
        anual = mat.groupby(mat.index.year).sum()
        anual.loc[config.ANO_FINAL] = series[n].loc[str(config.ANO_FINAL)].sum()
        tab[n] = anual.sort_index()
    return tab


def prever_teste(series, config_):
    """Previsão de 2019–2024 de cada cenário, com ajuste até 2018."""
    out = {}
    for n in config.SERIES:
        y = series[n]
        tr, te = y.index[y.index.year <= config.CORTE], y.index[y.index.year > config.CORTE]
        out[n] = pd.DataFrame({rot: ajustar_prever(y, tr, te, spec_da_linha(r))[0]
                               for rot, r in config_[n].items()})[ORDEM]
    return out


def resumo_2030(plano, tabelas, config_, central):
    linhas = []
    for n in config.SERIES:
        t, r = tabelas[n], config_[n][central[n]]
        p = plano[(plano["Série"] == n) & (plano["Cenário"] == r["Cenário"]) & (plano["Interação"] == r["Interação"])]
        linhas.append({"Série": config.TITULOS[n], "Experimento central": r["ID"], "Cenário central": central[n],
                       "Janela": r["Janela (anos)"], "Interação": r["Interação"],
                       "2024 real (Mt)": t.loc[2024, central[n]] / 1000,
                       "2030 central (Mt)": t.loc[2030, central[n]] / 1000,
                       "Var. vs 2024 (%)": (t.loc[2030, central[n]] / t.loc[2024, central[n]] - 1) * 100,
                       "Faixa cenários mín. (Mt)": t.loc[2030].min() / 1000,
                       "Faixa cenários máx. (Mt)": t.loc[2030].max() / 1000,
                       "Sensib. janela mín. (Mt)": p["Emissão_2030 (Mt)"].min(),
                       "Sensib. janela máx. (Mt)": p["Emissão_2030 (Mt)"].max(),
                       "MAPE_CV (%)": r["MAPE_CV"], "MAPE teste (%)": r["MAPE (%)"]})
    return pd.DataFrame(linhas)


def coeficientes(series, config_, central):
    """Coeficientes do modelo central ajustado com 1970–2024 (kt/mês)."""
    linhas = []
    for n in config.SERIES:
        _, reg = ajustar_prever(series[n], series.index, indice_futuro(), spec_da_linha(config_[n][central[n]]))
        coefs = pd.Series(reg.coef_, index=reg.feature_names_in_, name=config.TITULOS[n])
        linhas.append(coefs.to_frame().T.assign(intercepto=reg.intercept_))
    return pd.concat(linhas)


def executar():
    """Roda a projeção e devolve tudo que as outras etapas usam."""
    series = series_mensais()
    plano = ler_plano()
    config_, central = configuracoes(plano)
    mensal = projetar(series, config_)
    tabelas = totais_anuais(series, mensal)
    return dict(series=series, plano=plano, config=config_, central=central, mensal=mensal, tabelas=tabelas)


def main():
    from src.graficos import graficos_modelo as graf
    r = executar()
    resumo = resumo_2030(r["plano"], r["tabelas"], r["config"], r["central"])
    coef = coeficientes(r["series"], r["config"], r["central"])
    anual = pd.concat({config.TITULOS[n]: t / 1000 for n, t in r["tabelas"].items()}, names=["Série", "Ano"])
    resumo.to_csv(config.TABELAS / "projecao_resumo_2030.csv", index=False)
    anual.to_csv(config.TABELAS / "projecao_anual_por_cenario_Mt.csv")
    coef.to_csv(config.TABELAS / "projecao_coeficientes_central.csv")

    figs = [graf.series_historicas(r["series"]),
            graf.projecao_mensal(r["series"], r["mensal"], r["central"], r["config"]),
            graf.projecao_anual(r["series"], r["tabelas"], r["central"]),
            graf.teste_cenarios(r["series"], prever_teste(r["series"], r["config"]), r["central"])]
    print(resumo[["Série", "Experimento central", "Cenário central", "2024 real (Mt)", "2030 central (Mt)",
                  "Var. vs 2024 (%)", "Faixa cenários mín. (Mt)", "Faixa cenários máx. (Mt)"]].round(1).to_string(index=False))
    print("\nFiguras:", ", ".join(f.name for f in figs))


if __name__ == "__main__":
    main()

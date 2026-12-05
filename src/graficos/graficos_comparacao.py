"""Figuras da comparação entre algoritmos."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from src import config
from src.graficos.salvar import COR_TEXTO, COR_TEXTO2, estilo, salvar

MODELOS = list(config.CORES_MODELOS)


def metricas(comp):
    """MAPE da validação cruzada e do teste (com IC 95%) por série e algoritmo."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    x, w = np.arange(len(config.SERIES)), 0.26
    for ax, (col, titulo) in zip(axes, [("MAPE_CV", "Validação cruzada (3 folds, 1970–2018)"),
                                        ("MAPE teste", "Teste 2019–2024 (barras: IC 95%)")]):
        for i, alg in enumerate(MODELOS):
            d = comp[comp["Algoritmo"] == alg].set_index("serie").loc[config.SERIES]
            erro = None
            if col == "MAPE teste":
                erro = [d[col] - d["IC95 inf."], d["IC95 sup."] - d[col]]
            ax.bar(x + (i - 1) * w, d[col], width=w - 0.03, color=config.CORES_MODELOS[alg], label=alg,
                   yerr=erro, error_kw=dict(ecolor="#555555", lw=1, capsize=3))
            for xi, v in zip(x + (i - 1) * w, d[col]):
                ax.text(xi, 0.3, f"{v:.1f}", ha="center", va="bottom", fontsize=8, color="white", rotation=90)
        ax.set_xticks(x)
        ax.set_xticklabels([config.TITULOS[s] for s in config.SERIES], fontsize=9)
        estilo(ax, titulo)
    axes[0].set_ylabel("MAPE (%) — menor é melhor", color=COR_TEXTO2)
    axes[0].legend(frameon=False, fontsize=9)
    fig.tight_layout()
    return salvar(fig, "comparacao_1_metricas")


def projecoes(series, proj):
    """Total anual real até 2024 e projeção de cada algoritmo até 2030."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 8.5))
    for ax, nome in zip(axes.flat, config.SERIES):
        anual = series[nome].groupby(series.index.year).sum() / 1000
        ax.plot(anual.loc[2005:2024].index, anual.loc[2005:2024].values, color=COR_TEXTO, lw=2.2, label="Real")
        v30 = {}
        for alg in MODELOS:
            p = proj[(nome, alg)]
            pa = p.groupby(p.index.year).sum() / 1000
            v30[alg] = pa.loc[config.ANO_PROJECAO]
            ax.plot([2024] + list(pa.index), [anual.loc[2024]] + list(pa.values),
                    color=config.CORES_MODELOS[alg], lw=2, ls="--", label=alg)
        for pos, alg in enumerate(sorted(v30, key=v30.get)):     # rótulos sem sobreposição
            ax.annotate(f"{v30[alg]:,.0f}".replace(",", "."), (2030, v30[alg]), xytext=(5, (pos - 1) * 10),
                        textcoords="offset points", va="center", fontsize=8.5, color=config.CORES_MODELOS[alg])
        ax.axvline(2024.5, color="#cccccc", lw=1)
        ax.set_xlim(2004, 2032.5)
        ax.set_ylabel("Mt/ano", color=COR_TEXTO2)
        estilo(ax, config.TITULOS[nome])
    axes.flat[0].legend(frameon=False, fontsize=9, loc="upper left")
    fig.suptitle("Projeção anual até 2030 de cada algoritmo (ajuste até 2024)", x=0.01, ha="left",
                 fontsize=12.5, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "comparacao_2_projecoes_2030")


def importancia(imp):
    """Quanto a árvore e o XGBoost usam a tendência (t) e os meses."""
    algs = imp.columns.get_level_values(0).unique()
    fig, axes = plt.subplots(1, len(algs), figsize=(14, 4.2), sharey=True)
    for ax, alg in zip(axes, algs):
        d = imp[alg]
        tend, meses = d.loc["t"], d.drop("t").sum()
        ax.barh(d.columns, tend, color=config.CORES_MODELOS[alg], label="Tendência (t)")
        ax.barh(d.columns, meses, left=tend, color="#b3b3b3", label="Soma dos 11 meses")
        for i, b in enumerate(tend):
            ax.text(b / 2, i, f"t = {b:.0%}", va="center", ha="center", fontsize=9, color="white")
        ax.set_xlim(0, 1)
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
        ax.set_title(alg, loc="left", fontsize=11, color=COR_TEXTO)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8.5, loc="lower center", bbox_to_anchor=(0.5, 1.08), ncol=2)
    fig.suptitle("Importância das variáveis: quanto cada modelo usa a tendência (t) e o mês",
                 x=0.01, y=1.06, ha="left", fontsize=12, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "comparacao_3_importancia_variaveis")


def residuos(res):
    """Resíduos percentuais mensais da regressão linear no teste."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 6.5), sharex=True)
    for ax, nome in zip(axes.flat, config.SERIES):
        r = res[nome]
        ax.bar(r.index, r.values, width=25, color=np.where(r >= 0, "#257de0", "#ec4647"))
        ax.axhline(0, color="#999999", lw=1)
        ax.axhline(r.mean(), color=COR_TEXTO, lw=1, ls="--")
        ax.text(r.index[0], r.mean(), f" viés médio {r.mean():+.1f}%", va="bottom", fontsize=8.5, color=COR_TEXTO)
        ax.set_ylabel("Resíduo (%)", color=COR_TEXTO2)
        estilo(ax, config.TITULOS[nome])
    fig.suptitle("Resíduos mensais da Regressão Linear no teste 2019–2024 (azul: subestimou; vermelho: superestimou)",
                 x=0.01, ha="left", fontsize=12, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "comparacao_4_residuos_RL")

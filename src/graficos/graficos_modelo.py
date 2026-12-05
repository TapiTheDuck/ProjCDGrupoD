"""Figuras das séries e da projeção da regressão linear."""
import matplotlib.pyplot as plt
import pandas as pd

from src import config
from src.graficos.salvar import COR_TEXTO, COR_TEXTO2, estilo, salvar

COR_SERIE = {"fossil": "#f47230", "bio": "#00b894", "ch4_co2e": "#257de0", "n2o_co2e": "#8e5cd9"}
COR_CENARIO = {"A) Tendência de longo prazo": "#257de0", "B) Tendência recente": "#f47230",
               "C) Estabilização (sem tendência)": "#00b894"}


def unidade(nome, periodo="mês"):
    return f"kt CO₂/{periodo}" if nome in ("fossil", "bio") else f"kt CO₂e/{periodo}"


def series_historicas(series):
    fig, axes = plt.subplots(len(config.SERIES), 1, figsize=(12, 3.2 * len(config.SERIES)), sharex=True)
    for ax, n in zip(axes, config.SERIES):
        ax.plot(series.index, series[n], color=COR_SERIE[n], lw=1)
        ax.set_ylabel(unidade(n), color=COR_TEXTO2)
        estilo(ax, f"{config.TITULOS[n]}: total mensal")
    fig.tight_layout()
    return salvar(fig, "series_mensais_1970_2024")


def projecao_mensal(series, mensal, central, config_):
    """Histórico desde 2005, faixa entre cenários e cenário central."""
    fig, axes = plt.subplots(len(config.SERIES), 1, figsize=(13, 4 * len(config.SERIES)))
    for ax, n in zip(axes, config.SERIES):
        mat, hist = mensal[n], series[n][series.index.year >= 2005]
        ax.plot(hist.index, hist.values, color=COR_TEXTO, lw=1.3, label="Histórico")
        ax.fill_between(mat.index, mat.min(axis=1), mat.max(axis=1), color="#ec4647", alpha=0.18, lw=0,
                        label="Faixa entre cenários")
        ax.plot(mat.index, mat[central[n]], color="#ec4647", lw=1.8,
                label=f"Central: {central[n]} ({config_[n][central[n]]['ID']})")
        ax.set_ylabel(unidade(n), color=COR_TEXTO2)
        ax.legend(frameon=False, fontsize=8, loc="upper left")
        estilo(ax, f"{config.TITULOS[n]}: projeção até 2030")
    fig.tight_layout()
    return salvar(fig, "projecao_mensal_2030")


def projecao_anual(series, tabelas, central):
    """Totais anuais 2015–2024 e projeção de cada cenário até 2030 (Mt/ano)."""
    anual_real = series.groupby(series.index.year).sum() / 1000
    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    for ax, n in zip(axes.flat, config.SERIES):
        real = anual_real.loc[2015:2024, n]
        ax.plot(real.index, real.values, "-o", color=COR_TEXTO, lw=2.5, label="Real")
        proj = tabelas[n].loc[2024:2030] / 1000
        for rot in proj.columns:
            c = rot == central[n]
            ax.plot(proj.index, proj[rot], "--o", color=COR_CENARIO[rot], lw=3 if c else 1.3,
                    alpha=1 if c else 0.7, ms=4, label=rot + (" (central)" if c else ""))
        ax.axvline(2024.5, color="#cccccc", lw=1)
        ax.set_ylabel(unidade(n, "ano").replace("kt", "Mt"), color=COR_TEXTO2)
        ax.legend(frameon=False, fontsize=8)
        estilo(ax, f"{config.TITULOS[n]}: total anual, real e projeção")
    fig.tight_layout()
    return salvar(fig, "projecao_anual")


def teste_cenarios(series, previsoes, central):
    """Teste 2019–2024: real × cada cenário (ajuste até 2018, melhor configuração de cada cenário)."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 8.5))
    for ax, n in zip(axes.flat, config.SERIES):
        p = previsoes[n]
        ax.plot(p.index, series.loc[p.index, n], color=COR_TEXTO, lw=2.2, label="Real")
        for rot in p.columns:
            c = rot == central[n]
            ax.plot(p.index, p[rot], color=COR_CENARIO[rot], lw=2 if c else 1.1, alpha=1 if c else 0.75,
                    label=rot + (" (central)" if c else ""))
        ax.set_ylabel(unidade(n), color=COR_TEXTO2)
        ax.legend(frameon=False, fontsize=7.5, loc="upper left", ncol=2)
        estilo(ax, f"{config.TITULOS[n]}: teste 2019–2024")
    fig.tight_layout()
    return salvar(fig, "projecao_teste_cenarios_2019_2024")

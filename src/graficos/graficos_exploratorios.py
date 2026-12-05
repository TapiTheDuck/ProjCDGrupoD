"""Figuras da análise exploratória."""
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

from src import config
from src.graficos.graficos_modelo import COR_SERIE, unidade
from src.graficos.salvar import COR_TEXTO, COR_TEXTO2, estilo, salvar

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def distribuicoes(series):
    """Histograma e densidade de cada série; a densidade é cortada em zero (não há emissão negativa)."""
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    for ax, n in zip(axes.flat, config.SERIES):
        y = series[n].to_numpy()
        ax.hist(y, bins=30, density=True, color=COR_SERIE[n], alpha=0.35, edgecolor="white")
        x = np.linspace(max(0, y.min() * 0.9), y.max() * 1.05, 300)
        ax.plot(x, gaussian_kde(y)(x), color=COR_SERIE[n], lw=2)
        ax.axvline(np.mean(y), color=COR_TEXTO, lw=1, ls="--")
        ax.axvline(np.median(y), color=COR_TEXTO2, lw=1, ls=":")
        ax.set_xlim(left=0)
        ax.set_xlabel(unidade(n), color=COR_TEXTO2)
        ax.set_ylabel("Densidade", color=COR_TEXTO2)
        ax.ticklabel_format(axis="y", style="sci", scilimits=(0, 0))
        estilo(ax, config.TITULOS[n])
    axes.flat[0].plot([], [], color=COR_TEXTO, ls="--", label="média")
    axes.flat[0].plot([], [], color=COR_TEXTO2, ls=":", label="mediana")
    axes.flat[0].legend(frameon=False, fontsize=9)
    fig.suptitle("Distribuição das emissões mensais, 1970–2024", x=0.01, ha="left", fontsize=12, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "eda_1_distribuicoes")


def series_anuais(series):
    """Total anual de cada série (Mt/ano)."""
    anual = series.groupby(series.index.year).sum() / 1000
    fig, ax = plt.subplots(figsize=(12, 5.5))
    for n in config.SERIES:
        ax.plot(anual.index, anual[n], color=COR_SERIE[n], lw=2)
        ax.annotate(config.TITULOS[n], (anual.index[-1], anual[n].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=COR_SERIE[n])
    ax.set_xlim(1970, 2033)
    ax.set_ylabel("Mt/ano (CH₄ e N₂O em CO₂e)", color=COR_TEXTO2)
    estilo(ax, "Evolução anual das emissões, 1970–2024")
    fig.tight_layout()
    return salvar(fig, "eda_2_series_anuais")


def sazonalidade(perfis):
    """Média de cada mês em relação à média do período, em duas décadas."""
    fig, axes = plt.subplots(1, len(perfis), figsize=(13, 4.6), sharey=True)
    for ax, (periodo, p) in zip(axes, perfis.items()):
        ax.axhline(100, color="#999999", lw=1)
        for n in config.SERIES:
            ax.plot(range(1, 13), p[n], "-o", ms=3.5, color=COR_SERIE[n], lw=1.8, label=config.TITULOS[n])
        ax.set_xticks(range(1, 13))
        ax.set_xticklabels(MESES, fontsize=9)
        estilo(ax, periodo)
    axes[0].set_ylabel("Índice (média do período = 100)", color=COR_TEXTO2)
    axes[0].legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.suptitle("Sazonalidade: emissão média de cada mês em relação à média do período",
                 x=0.01, ha="left", fontsize=12, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "eda_3_sazonalidade")


def _heatmap(ax, m, titulo):
    im = ax.imshow(m.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(m.columns)))
    ax.set_xticklabels(m.columns, rotation=35, ha="right", fontsize=9)
    ax.set_yticks(range(len(m.index)))
    ax.set_yticklabels(m.index, fontsize=9)
    for i in range(len(m.index)):
        for j in range(len(m.columns)):
            v = m.iat[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9, color="white" if abs(v) > 0.6 else COR_TEXTO)
    ax.set_title(titulo, loc="left", fontsize=10.5, color=COR_TEXTO)
    return im


def correlacao(niveis, variacoes):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6), gridspec_kw=dict(width_ratios=[5, 4]))
    _heatmap(axes[0], niveis, "Níveis mensais (inclui o tempo t)")
    im = _heatmap(axes[1], variacoes, "Variação anual (%), sem o efeito da tendência")
    fig.subplots_adjust(left=0.1, right=0.88, wspace=0.45, bottom=0.2)
    fig.colorbar(im, cax=fig.add_axes([0.9, 0.25, 0.015, 0.55]), label="Correlação de Pearson")
    fig.suptitle("Correlação entre as séries", x=0.01, ha="left", fontsize=12, color=COR_TEXTO)
    return salvar(fig, "eda_4_correlacao")


def participacoes(gas, bio, n_setores=6):
    """2024: emissões por gás (Mt CO2e) e composição do CO2 de biomassa por setor."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw=dict(width_ratios=[4, 5]))
    ordem = {"CO2bio": "CO₂ biomassa", "CH4": "CH₄", "CO2": "CO₂ fóssil", "N2O": "N₂O"}
    cores = {"CO2bio": COR_SERIE["bio"], "CH4": COR_SERIE["ch4_co2e"], "CO2": COR_SERIE["fossil"], "N2O": COR_SERIE["n2o_co2e"]}
    g = gas.reindex(list(ordem)).sort_values()
    axes[0].barh([ordem[i] for i in g.index], g, color=[cores[i] for i in g.index], height=0.6)
    for i, v in enumerate(g):
        axes[0].text(v + 10, i, f"{v:,.0f}".replace(",", "."), va="center", fontsize=9, color=COR_TEXTO2)
    axes[0].set_xlabel("Mt CO₂e em 2024", color=COR_TEXTO2)
    estilo(axes[0], "Emissões por gás")
    axes[0].grid(False)

    top = bio.head(n_setores)
    outros = bio["2024 (Mt)"].iloc[n_setores:].sum()
    nomes = list(top["Setor"]) + ["Demais setores"]
    vals = list(top["2024 (Mt)"]) + [outros]
    axes[1].barh(nomes[::-1], vals[::-1], color=COR_SERIE["bio"], height=0.6)
    total = bio["2024 (Mt)"].sum()
    for i, v in enumerate(vals[::-1]):
        axes[1].text(v + 5, i, f"{v:,.0f} Mt ({v / total:.0%})".replace(",", "."), va="center", fontsize=9, color=COR_TEXTO2)
    axes[1].set_xlim(0, max(vals) * 1.3)
    axes[1].set_xlabel("Mt CO₂ em 2024", color=COR_TEXTO2)
    estilo(axes[1], "CO₂ de biomassa por setor")
    axes[1].grid(False)
    fig.tight_layout()
    return salvar(fig, "eda_5_participacoes_2024")

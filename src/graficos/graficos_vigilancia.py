"""Figuras da vigilância setorial."""
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

from src.graficos.salvar import COR_TEXTO, COR_TEXTO2, estilo, salvar

COR_ALERTA, COR_GRANDE, COR_NEUTRA = "#f47230", "#257de0", "#b3b3b3"
COR_CLASSE = {"Em ascensão (vigiar)": COR_ALERTA, "Grande e crescendo": COR_GRANDE}
COR_GRUPO = {"Pecuária": "#257de0", "Energia e indústria": "#f47230", "Transporte": "#00b894",
             "Agricultura e solos": "#f0a500", "Resíduos e saneamento": "#ec7eac"}
LEGENDA_CLASSES = [Patch(color=COR_ALERTA, label="Em ascensão (vigiar)"),
                   Patch(color=COR_GRANDE, label="Grande e crescendo"),
                   Patch(color=COR_NEUTRA, label="Demais setores")]


def _rotulo(ax, x, y, texto, desloc=(6, 4, "left")):
    dx, dy, ha = desloc
    ax.annotate(texto, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, fontsize=8.5, color=COR_TEXTO)


def pizza_grupos(grupos, total24):
    """Onde estão as emissões em 2024, por área."""
    g = grupos["2024 (Mt)"].sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 7))
    fatias, _ = ax.pie(g, colors=[COR_GRUPO[i] for i in g.index], startangle=90, counterclock=False,
                       wedgeprops=dict(edgecolor="white", linewidth=3))
    for f, (nome, val) in zip(fatias, g.items()):
        ang = np.deg2rad((f.theta1 + f.theta2) / 2)
        x, y = np.cos(ang), np.sin(ang)
        ax.text(0.62 * x, 0.62 * y, f"{val / total24:.0%}", ha="center", va="center", fontsize=18,
                fontweight="bold", color="white")
        ax.annotate(f"{nome}\n{val:,.0f} Mt".replace(",", "."), (x, y), xytext=(1.3 * x, 1.25 * y),
                    ha="left" if x > 0 else "right", va="center", fontsize=13, color=COR_TEXTO,
                    arrowprops=dict(arrowstyle="-", color="#999999"))
    total = f"{total24:,.0f}".replace(",", ".")
    ax.set_title(f"Brasil, 2024: {total} Mt CO₂e (CO₂ fóssil, CH₄ e N₂O; sem uso da terra). Fonte: EDGAR 2025.",
                 y=-0.08, fontsize=10, color=COR_TEXTO2)
    return salvar(fig, "vigilancia_0_pizza_grupos")


def matriz(v, info):
    """Tamanho do setor em 2024 × variação projetada até 2030."""
    r = v.loc[info["relevantes"]]
    limiar = info["limiar"]
    fig, ax = plt.subplots(figsize=(12, 7))
    ax.axhspan(limiar, r["Var. 2024→2030 (%)"].max() + 5, color=COR_ALERTA, alpha=0.06, lw=0)
    ax.axhline(0, color="#999999", lw=1)
    ax.axhline(limiar, color=COR_ALERTA, lw=1, ls="--")
    ax.text(r["2024 (Mt)"].min() * 0.95, limiar + 0.8, f"limiar de alerta: {limiar:.1f}% (2× o conjunto)",
            color=COR_TEXTO2, fontsize=9, va="bottom")
    classe = r["Classificação"].where(r["Classificação"].isin(COR_CLASSE), "Demais setores")
    for cls in ["Em ascensão (vigiar)", "Grande e crescendo", "Demais setores"]:
        g = r[classe == cls]
        ax.scatter(g["2024 (Mt)"], g["Var. 2024→2030 (%)"], s=70, color=COR_CLASSE.get(cls, COR_NEUTRA),
                   edgecolor="white", linewidth=1.5, zorder=3, label=cls)
    ajustes = {"4.D": (0, 9, "center"), "4.A": (6, -13, "left"), "3.C.4": (6, -13, "left"),
               "2.A.1": (6, -13, "left"), "3.C.1": (-6, 6, "right")}
    for cod, l in r.iterrows():
        if l["Classificação"] in COR_CLASSE or abs(l["Δ 2024→2030 (Mt)"]) >= 9:
            _rotulo(ax, l["2024 (Mt)"], l["Var. 2024→2030 (%)"], l["Setor"], ajustes.get(cod, (6, 4, "left")))
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:g}"))
    ax.set_xlim(right=r["2024 (Mt)"].max() * 2.2)
    ax.set_xlabel("Emissão em 2024 (Mt CO₂e, escala log)", color=COR_TEXTO2)
    ax.set_ylabel("Variação projetada 2024→2030 (%)", color=COR_TEXTO2)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    estilo(ax, "Tamanho do setor × ritmo de crescimento projetado (tendência dos últimos 10 anos)")
    fig.tight_layout()
    return salvar(fig, "vigilancia_1_matriz")


def aumento_por_setor(v, info):
    """Δ 2024→2030 por setor relevante."""
    d = v.loc[info["relevantes"]].sort_values("Δ 2024→2030 (Mt)")
    fig, ax = plt.subplots(figsize=(11, 9))
    ax.barh(d["Setor"], d["Δ 2024→2030 (Mt)"], height=0.7,
            color=[COR_CLASSE.get(c, COR_NEUTRA) for c in d["Classificação"]])
    ax.axvline(0, color="#999999", lw=1)
    for i, (val, pct) in enumerate(zip(d["Δ 2024→2030 (Mt)"], d["Var. 2024→2030 (%)"])):
        if abs(val) >= 1:
            ax.text(val + (0.4 if val >= 0 else -0.4), i, f"{val:+.1f} Mt ({pct:+.0f}%)", va="center",
                    ha="left" if val >= 0 else "right", fontsize=8.5, color=COR_TEXTO2)
    ax.set_xlim(d["Δ 2024→2030 (Mt)"].min() - 16, d["Δ 2024→2030 (Mt)"].max() + 14)
    ax.set_xlabel("Variação projetada da emissão anual, 2024→2030 (Mt CO₂e)", color=COR_TEXTO2)
    ax.tick_params(axis="y", labelsize=9, length=0)
    ax.legend(handles=LEGENDA_CLASSES, frameon=False, fontsize=9, loc="lower right")
    estilo(ax, "De onde vem o aumento projetado até 2030")
    ax.grid(False)
    fig.tight_layout()
    return salvar(fig, "vigilancia_2_aumento_por_setor")


def trajetorias(v, alerta, info, n=8):
    """Histórico 2005–2024 e projeção dos setores em alerta (faixa = janelas de 5 a 15 anos)."""
    foco = alerta.sort_values("Δ 2024→2030 (Mt)", ascending=False).index[:n]
    ncol = 4
    nlin = int(np.ceil(len(foco) / ncol))
    fig, axes = plt.subplots(nlin, ncol, figsize=(4 * ncol, 3.3 * nlin), squeeze=False)
    proj = info["proj"]
    jan_central = 10
    for ax, cod in zip(axes.flat, foco):
        hist = info["anual"].loc[2005:2024, cod]
        todas = pd.concat([p[cod] for p in proj.values()], axis=1)
        cor = COR_CLASSE[v.loc[cod, "Classificação"]]
        ax.plot(hist.index, hist.values, color=COR_TEXTO, lw=2)
        ax.fill_between(todas.index, todas.min(axis=1), todas.max(axis=1), color=cor, alpha=0.18, lw=0)
        ax.plot([2024] + list(proj[jan_central].index), [hist.loc[2024]] + list(proj[jan_central][cod]),
                color=cor, lw=2, ls="--")
        ax.axvline(2024.5, color="#cccccc", lw=1)
        ax.set_ylim(bottom=0)
        ax.tick_params(labelsize=8)
        estilo(ax)
        ax.set_title(f"{v.loc[cod, 'Setor']}\n{v.loc[cod, 'Var. 2024→2030 (%)']:+.0f}% até 2030",
                     fontsize=9.5, loc="left", color=COR_TEXTO)
    for ax in axes.flat[len(foco):]:
        ax.axis("off")
    fig.supylabel("Mt CO₂e/ano", fontsize=10, color=COR_TEXTO2)
    fig.suptitle("Setores em alerta: histórico 2005–2024 (preto) e projeção até 2030 "
                 "(tracejado; faixa = janelas de 5 a 15 anos)", x=0.01, ha="left", fontsize=11.5, color=COR_TEXTO)
    fig.tight_layout()
    return salvar(fig, "vigilancia_3_trajetorias")


def retrospectivo(ret, r, n_top):
    """Aumento previsto em 2018 × aumento real 2018→2024."""
    fig, ax = plt.subplots(figsize=(8, 7))
    destaque = r["top_prev"] | r["top_real"]
    cores = [COR_ALERTA if c in r["acertos"] else (COR_GRANDE if c in destaque else COR_NEUTRA) for c in ret.index]
    ax.axhline(0, color="#eeeeee", lw=1)
    ax.axvline(0, color="#eeeeee", lw=1)
    ax.scatter(ret["Δ previsto (Mt)"], ret["Δ real (Mt)"], s=70, color=cores, edgecolor="white", linewidth=1.5, zorder=3)
    ajustes = {"4.A": (-6, 7, "right"), "4.D": (6, -12, "left"), "1.A.1.a": (-6, 8, "right"),
               "2.A.1": (-6, 6, "right")}
    for cod, l in ret.iterrows():
        if cod in destaque:
            _rotulo(ax, l["Δ previsto (Mt)"], l["Δ real (Mt)"], l["Setor"], ajustes.get(cod, (6, 4, "left")))
    lo = min(ret["Δ previsto (Mt)"].min(), ret["Δ real (Mt)"].min()) - 5
    hi = max(ret["Δ previsto (Mt)"].max(), ret["Δ real (Mt)"].max()) + 8
    ax.plot([lo, hi], [lo, hi], color="#cccccc", lw=1, ls="--", zorder=1)
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_xlabel("Aumento previsto em 2018 para 2018→2024 (Mt CO₂e)", color=COR_TEXTO2)
    ax.set_ylabel("Aumento real 2018→2024 (Mt CO₂e)", color=COR_TEXTO2)
    ax.legend(handles=[Patch(color=COR_ALERTA, label=f"Entre os {n_top} maiores aumentos previstos e reais"),
                       Patch(color=COR_GRANDE, label="Só em uma das listas"),
                       Patch(color=COR_NEUTRA, label="Demais setores")], frameon=False, fontsize=9, loc="upper left")
    estilo(ax, "Teste retrospectivo: previsto em 2018 × observado até 2024\n(linha tracejada = acerto perfeito)")
    ax.grid(False)
    fig.tight_layout()
    return salvar(fig, "vigilancia_4_teste_retrospectivo")

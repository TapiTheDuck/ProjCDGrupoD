"""Estilo comum e gravação das figuras em docs/figuras."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src import config  # noqa: E402

COR_TEXTO, COR_TEXTO2, COR_GRADE = "#191919", "#666666", "#eeeeee"


def estilo(ax, titulo=None):
    if titulo:
        ax.set_title(titulo, loc="left", fontsize=11, color=COR_TEXTO)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color=COR_GRADE)
    ax.set_axisbelow(True)


def salvar(fig, nome):
    """Grava docs/figuras/<nome>.png (200 dpi) e fecha a figura."""
    config.FIGURAS.mkdir(parents=True, exist_ok=True)
    caminho = config.FIGURAS / f"{nome}.png"
    fig.savefig(caminho, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return caminho

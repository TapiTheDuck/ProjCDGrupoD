"""Inferência sobre os erros do teste: IC por bootstrap de blocos e testes pareados.

(Os testes HAC/Newey-West da apresentação serão adicionados aqui depois.)
"""
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from src import config

N_BOOT, BLOCO = 2000, 12          # blocos de 12 meses preservam a sazonalidade e a dependência


def ic_mape_bootstrap(erro_pct, n_boot=N_BOOT, bloco=BLOCO, semente=config.SEMENTE):
    """IC 95% do MAPE por bootstrap de blocos móveis."""
    rng = np.random.default_rng(semente)
    e = np.asarray(erro_pct)
    n_blocos = len(e) // bloco
    inicios = np.arange(len(e) - bloco + 1)
    medias = [np.mean(np.concatenate([e[i:i + bloco] for i in rng.choice(inicios, n_blocos)]))
              for _ in range(n_boot)]
    return np.percentile(medias, [2.5, 97.5])


def holm(p):
    """Correção de Holm para várias comparações."""
    p = pd.Series(p, dtype=float)
    ordem = p.sort_values().index
    m = len(p)
    ajust = np.maximum.accumulate([min(1, (m - i) * p[j]) for i, j in enumerate(ordem)])
    return pd.Series(ajust, index=ordem).reindex(p.index)


def wilcoxon_pareado(e_a, e_b):
    """H0: os erros percentuais absolutos mensais de A e B têm a mesma mediana."""
    return wilcoxon(e_a, e_b).pvalue

"""Roda o projeto inteiro, na ordem: tratamento → regressão → árvores → comparação → projeção → vigilância.

Uso (na raiz do repositório):
    python executar_tudo.py                 # usa as bases de dados/processados (se existirem)
    python executar_tudo.py --tratamento    # recria as bases a partir das planilhas brutas
    python executar_tudo.py --rapido        # pula os planos de experimentação (usa as tabelas já salvas)
Tempo total: cerca de 5 minutos (mais 2 minutos com --tratamento).
"""
import argparse
import time

from src import config
from src import analise_exploratoria
from src.avaliacao import comparacao, variacao_folds
from src.dados import tratamento
from src.experimentacao import especificacoes_iniciais, gerar_plano, gerar_plano_arvores
from src.projecao import ndc, projecao_2030
from src.vigilancia import retrospectivo, setores


def etapa(titulo, funcao):
    print(f"\n{'=' * 70}\n{titulo}\n{'=' * 70}")
    inicio = time.time()
    funcao()
    print(f"({time.time() - inicio:.0f} s)")


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--tratamento", action="store_true", help="recria as bases tratadas")
    args.add_argument("--rapido", action="store_true", help="pula os planos de experimentação")
    a = args.parse_args()

    if a.tratamento or not config.BASE_GHG.exists():
        etapa("1. Tratamento dos dados", tratamento.gerar_bases)
    etapa("2. Análise exploratória", analise_exploratoria.main)
    if not a.rapido:
        etapa("2b. Regressão linear: especificações iniciais", especificacoes_iniciais.main)
        etapa("3. Regressão linear: plano de experimentação", gerar_plano.main)
        etapa("4. Árvore de regressão e XGBoost: plano de experimentação", gerar_plano_arvores.main)
    etapa("5. Comparação entre algoritmos", comparacao.main)
    etapa("5b. Sensibilidade ao número de folds", variacao_folds.main)
    etapa("6. Projeção 2030", projecao_2030.main)
    etapa("7. Comparação com a NDC", ndc.main)
    etapa("8. Vigilância setorial", setores.main)
    etapa("9. Teste retrospectivo da vigilância", retrospectivo.main)
    print(f"\nPronto. Tabelas em {config.TABELAS.relative_to(config.RAIZ)}/ e figuras em "
          f"{config.FIGURAS.relative_to(config.RAIZ)}/.")


if __name__ == "__main__":
    main()

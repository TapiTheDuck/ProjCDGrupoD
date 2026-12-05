"""Métricas de erro usadas em todos os modelos."""
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def metricas(y_real, y_prev):
    """MAE, RMSE (na unidade da série) e MAPE (%)."""
    mae = mean_absolute_error(y_real, y_prev)
    rmse = np.sqrt(mean_squared_error(y_real, y_prev))
    mape = np.mean(np.abs((y_real - y_prev) / y_real)) * 100
    return mae, rmse, mape


def mape(y_real, y_prev):
    return metricas(y_real, y_prev)[2]


def r2(y_real, y_prev):
    return r2_score(y_real, y_prev)

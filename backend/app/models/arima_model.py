"""
Modelo ARIMA para predicciones de series temporales básicas
"""
import pandas as pd
import numpy as np
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller
from sklearn.metrics import mean_absolute_error, mean_squared_error
import warnings
warnings.filterwarnings('ignore')


class ARIMAPredictor:
    """Predictor basado en ARIMA para series temporales"""
    
    def __init__(self, order=(1, 1, 1)):
        self.order = order
        self.model = None
        self.fitted_model = None
        
    def prepare_data(self, df, producto_nombre):
        """
        Preparar datos para ARIMA
        
        Args:
            df: DataFrame con columnas [fecha, producto, cantidad]
            producto_nombre: Nombre del producto a predecir
            
        Returns:
            Serie temporal preparada
        """
        # Filtrar por producto
        df_producto = df[df['producto'] == producto_nombre].copy()
        
        # Asegurar que fecha es datetime
        df_producto['fecha'] = pd.to_datetime(df_producto['fecha'])
        
        # Ordenar por fecha
        df_producto = df_producto.sort_values('fecha')
        
        # Agrupar por fecha (suma de cantidades si hay duplicados)
        df_producto = df_producto.groupby('fecha')['cantidad'].sum().reset_index()
        
        # Crear serie temporal
        df_producto.set_index('fecha', inplace=True)
        
        # Rellenar fechas faltantes con interpolación
        df_producto = df_producto.asfreq('D')
        df_producto['cantidad'] = df_producto['cantidad'].interpolate(method='linear')
        
        return df_producto['cantidad']
    
    def check_stationarity(self, series):
        """
        Verificar estacionariedad de la serie
        
        Returns:
            bool: True si es estacionaria
        """
        result = adfuller(series.dropna())
        return result[1] < 0.05  # p-value < 0.05 indica estacionariedad
    
    def auto_tune_order(self, series, max_p=3, max_d=2, max_q=3):
        """
        Encontrar el mejor orden (p,d,q) para ARIMA
        
        Returns:
            tuple: Mejor orden (p, d, q)
        """
        best_aic = np.inf
        best_order = (1, 1, 1)
        
        for p in range(max_p + 1):
            for d in range(max_d + 1):
                for q in range(max_q + 1):
                    try:
                        model = ARIMA(series, order=(p, d, q))
                        fitted = model.fit()
                        if fitted.aic < best_aic:
                            best_aic = fitted.aic
                            best_order = (p, d, q)
                    except:
                        continue
        
        return best_order
    
    def train(self, series, auto_tune=True):
        """
        Entrenar modelo ARIMA
        
        Args:
            series: Serie temporal de pandas
            auto_tune: Si True, busca el mejor orden automáticamente
            
        Returns:
            dict: Métricas de entrenamiento
        """
        if auto_tune:
            self.order = self.auto_tune_order(series)
        
        # Dividir en train/test (80/20)
        train_size = int(len(series) * 0.8)
        train, test = series[:train_size], series[train_size:]
        
        # Entrenar modelo
        self.model = ARIMA(train, order=self.order)
        self.fitted_model = self.model.fit()
        
        # Predecir en test
        predictions = self.fitted_model.forecast(steps=len(test))
        
        # Calcular métricas
        mae = mean_absolute_error(test, predictions)
        rmse = np.sqrt(mean_squared_error(test, predictions))
        mape = np.mean(np.abs((test - predictions) / test)) * 100
        
        # Calcular precisión (100 - MAPE)
        accuracy = 100 - mape
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'mape': float(mape),
            'accuracy': float(accuracy),
            'order': self.order,
            'train_size': train_size,
            'test_size': len(test)
        }
    
    def predict(self, steps=7):
        """
        Realizar predicciones
        
        Args:
            steps: Número de días a predecir
            
        Returns:
            dict: Predicciones con intervalos de confianza
        """
        if self.fitted_model is None:
            raise ValueError("Modelo no entrenado. Llama a train() primero.")
        
        # Predicción
        forecast = self.fitted_model.forecast(steps=steps)
        
        # Intervalos de confianza (95%)
        forecast_df = self.fitted_model.get_forecast(steps=steps)
        conf_int = forecast_df.conf_int()
        
        # Preparar resultado
        predictions = []
        for i in range(steps):
            predictions.append({
                'dia': i + 1,
                'cantidad_predicha': float(max(0, forecast.iloc[i])),  # No negativos
                'intervalo_min': float(max(0, conf_int.iloc[i, 0])),
                'intervalo_max': float(conf_int.iloc[i, 1])
            })
        
        return predictions
    
    def predict_with_dates(self, steps=7, start_date=None):
        """
        Realizar predicciones con fechas específicas
        
        Args:
            steps: Número de días a predecir
            start_date: Fecha de inicio (si None, usa el día siguiente al último dato)
            
        Returns:
            DataFrame: Predicciones con fechas
        """
        predictions = self.predict(steps)
        
        if start_date is None:
            start_date = pd.Timestamp.now().normalize()
        else:
            start_date = pd.to_datetime(start_date)
        
        # Añadir fechas
        for i, pred in enumerate(predictions):
            pred['fecha'] = (start_date + pd.Timedelta(days=i)).strftime('%Y-%m-%d')
        
        return pd.DataFrame(predictions)


def predict_producto_arima(df, producto_nombre, dias_prediccion=7, auto_tune=True):
    """
    Función helper para predecir un producto usando ARIMA
    
    Args:
        df: DataFrame con datos históricos
        producto_nombre: Nombre del producto
        dias_prediccion: Días a predecir
        auto_tune: Optimizar parámetros automáticamente
        
    Returns:
        dict: Predicciones y métricas
    """
    predictor = ARIMAPredictor()
    
    # Preparar datos
    series = predictor.prepare_data(df, producto_nombre)
    
    if len(series) < 14:
        return {
            'error': 'Datos insuficientes. Se requieren al menos 14 días de historial.',
            'producto': producto_nombre
        }
    
    # Entrenar
    metrics = predictor.train(series, auto_tune=auto_tune)
    
    # Predecir
    predictions_df = predictor.predict_with_dates(steps=dias_prediccion)
    
    return {
        'producto': producto_nombre,
        'modelo': 'ARIMA',
        'orden': predictor.order,
        'metricas': metrics,
        'predicciones': predictions_df.to_dict('records')
    }

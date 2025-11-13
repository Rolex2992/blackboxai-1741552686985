"""
Modelo de Regresión Múltiple para análisis multivariable
"""
import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import warnings
warnings.filterwarnings('ignore')


class RegressionPredictor:
    """Predictor basado en regresión múltiple"""
    
    def __init__(self, model_type='ridge'):
        """
        Args:
            model_type: 'linear', 'ridge', o 'random_forest'
        """
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.feature_columns = []
        
        if model_type == 'linear':
            self.model = LinearRegression()
        elif model_type == 'ridge':
            self.model = Ridge(alpha=1.0)
        elif model_type == 'random_forest':
            self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        else:
            raise ValueError(f"Tipo de modelo no soportado: {model_type}")
    
    def prepare_data(self, df, producto_nombre):
        """
        Preparar datos para regresión
        
        Args:
            df: DataFrame con columnas [fecha, producto, cantidad, temperatura, precipitacion, es_evento]
            producto_nombre: Nombre del producto a predecir
            
        Returns:
            DataFrame preparado
        """
        # Filtrar por producto
        df_producto = df[df['producto'] == producto_nombre].copy()
        
        # Asegurar que fecha es datetime
        df_producto['fecha'] = pd.to_datetime(df_producto['fecha'])
        
        # Ordenar por fecha
        df_producto = df_producto.sort_values('fecha')
        
        # Agrupar por fecha
        agg_dict = {'cantidad': 'sum'}
        if 'temperatura' in df_producto.columns:
            agg_dict['temperatura'] = 'mean'
        if 'precipitacion' in df_producto.columns:
            agg_dict['precipitacion'] = 'mean'
        if 'es_evento' in df_producto.columns:
            agg_dict['es_evento'] = 'max'
        if 'precio_unitario' in df_producto.columns:
            agg_dict['precio_unitario'] = 'mean'
        
        df_producto = df_producto.groupby('fecha').agg(agg_dict).reset_index()
        
        # Crear serie temporal completa
        df_producto.set_index('fecha', inplace=True)
        df_producto = df_producto.asfreq('D')
        
        # Rellenar valores faltantes
        df_producto['cantidad'] = df_producto['cantidad'].interpolate(method='linear')
        
        # Variables externas
        if 'temperatura' in df_producto.columns:
            df_producto['temperatura'] = df_producto['temperatura'].fillna(df_producto['temperatura'].mean())
        else:
            df_producto['temperatura'] = 20.0
            
        if 'precipitacion' in df_producto.columns:
            df_producto['precipitacion'] = df_producto['precipitacion'].fillna(0)
        else:
            df_producto['precipitacion'] = 0.0
            
        if 'es_evento' in df_producto.columns:
            df_producto['es_evento'] = df_producto['es_evento'].fillna(0)
        else:
            df_producto['es_evento'] = 0
        
        # Características temporales
        df_producto['dia_semana'] = df_producto.index.dayofweek
        df_producto['dia_mes'] = df_producto.index.day
        df_producto['mes'] = df_producto.index.month
        df_producto['es_fin_semana'] = (df_producto['dia_semana'] >= 5).astype(int)
        
        # Características de lag (valores pasados)
        df_producto['cantidad_lag1'] = df_producto['cantidad'].shift(1)
        df_producto['cantidad_lag7'] = df_producto['cantidad'].shift(7)
        df_producto['cantidad_media_7d'] = df_producto['cantidad'].rolling(window=7).mean()
        
        # Eliminar filas con NaN
        df_producto = df_producto.dropna()
        
        return df_producto
    
    def train(self, df_prepared):
        """
        Entrenar modelo de regresión
        
        Args:
            df_prepared: DataFrame preparado
            
        Returns:
            dict: Métricas de entrenamiento
        """
        # Definir características
        self.feature_columns = [
            'temperatura', 'precipitacion', 'es_evento',
            'dia_semana', 'dia_mes', 'mes', 'es_fin_semana',
            'cantidad_lag1', 'cantidad_lag7', 'cantidad_media_7d'
        ]
        
        # Filtrar solo columnas disponibles
        self.feature_columns = [col for col in self.feature_columns if col in df_prepared.columns]
        
        X = df_prepared[self.feature_columns].values
        y = df_prepared['cantidad'].values
        
        if len(X) < 14:
            return {
                'error': 'Datos insuficientes. Se requieren al menos 14 días de historial.'
            }
        
        # Dividir en train/test (80/20)
        train_size = int(len(X) * 0.8)
        X_train, X_test = X[:train_size], X[train_size:]
        y_train, y_test = y[:train_size], y[train_size:]
        
        # Normalizar características
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Entrenar modelo
        self.model.fit(X_train_scaled, y_train)
        
        # Predecir en test
        y_pred = self.model.predict(X_test_scaled)
        
        # Calcular métricas
        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)
        mape = np.mean(np.abs((y_test - y_pred) / (y_test + 1e-10))) * 100
        accuracy = 100 - mape
        
        # Importancia de características (solo para Random Forest)
        feature_importance = {}
        if self.model_type == 'random_forest':
            importances = self.model.feature_importances_
            feature_importance = {
                feat: float(imp) 
                for feat, imp in zip(self.feature_columns, importances)
            }
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'r2': float(r2),
            'mape': float(mape),
            'accuracy': float(accuracy),
            'train_size': train_size,
            'test_size': len(X_test),
            'feature_importance': feature_importance
        }
    
    def predict(self, df_prepared, external_data=None, steps=7):
        """
        Realizar predicciones
        
        Args:
            df_prepared: DataFrame preparado con datos históricos
            external_data: DataFrame con datos externos futuros
            steps: Número de días a predecir
            
        Returns:
            list: Predicciones
        """
        if self.model is None:
            raise ValueError("Modelo no entrenado. Llama a train() primero.")
        
        predictions = []
        
        # Obtener últimos valores para lags
        last_values = df_prepared['cantidad'].values[-7:]
        
        # Fecha de inicio
        start_date = df_prepared.index[-1] + pd.Timedelta(days=1)
        
        for step in range(steps):
            current_date = start_date + pd.Timedelta(days=step)
            
            # Crear características para el día a predecir
            features = {}
            
            # Características temporales
            features['dia_semana'] = current_date.dayofweek
            features['dia_mes'] = current_date.day
            features['mes'] = current_date.month
            features['es_fin_semana'] = 1 if current_date.dayofweek >= 5 else 0
            
            # Características externas
            if external_data is not None and step < len(external_data):
                if 'temperatura' in external_data.columns:
                    features['temperatura'] = external_data.iloc[step]['temperatura']
                if 'precipitacion' in external_data.columns:
                    features['precipitacion'] = external_data.iloc[step]['precipitacion']
                if 'es_evento' in external_data.columns:
                    features['es_evento'] = external_data.iloc[step]['es_evento']
            
            # Valores por defecto si no hay datos externos
            if 'temperatura' not in features:
                features['temperatura'] = df_prepared['temperatura'].mean()
            if 'precipitacion' not in features:
                features['precipitacion'] = 0
            if 'es_evento' not in features:
                features['es_evento'] = 0
            
            # Características de lag
            if len(last_values) >= 1:
                features['cantidad_lag1'] = last_values[-1]
            if len(last_values) >= 7:
                features['cantidad_lag7'] = last_values[-7]
                features['cantidad_media_7d'] = np.mean(last_values[-7:])
            else:
                features['cantidad_lag7'] = last_values[0]
                features['cantidad_media_7d'] = np.mean(last_values)
            
            # Crear array de características en el orden correcto
            X_pred = np.array([[features.get(col, 0) for col in self.feature_columns]])
            
            # Normalizar y predecir
            X_pred_scaled = self.scaler.transform(X_pred)
            pred = self.model.predict(X_pred_scaled)[0]
            
            # Calcular intervalo de confianza (±10% como estimación)
            conf_interval = pred * 0.10
            
            predictions.append({
                'dia': step + 1,
                'fecha': current_date.strftime('%Y-%m-%d'),
                'cantidad_predicha': float(max(0, pred)),
                'intervalo_min': float(max(0, pred - conf_interval)),
                'intervalo_max': float(pred + conf_interval)
            })
            
            # Actualizar last_values con la predicción
            last_values = np.append(last_values[1:], pred)
        
        return predictions


def predict_producto_regression(df, producto_nombre, dias_prediccion=7, external_data=None, model_type='ridge'):
    """
    Función helper para predecir un producto usando regresión
    
    Args:
        df: DataFrame con datos históricos
        producto_nombre: Nombre del producto
        dias_prediccion: Días a predecir
        external_data: Datos externos futuros
        model_type: Tipo de modelo ('linear', 'ridge', 'random_forest')
        
    Returns:
        dict: Predicciones y métricas
    """
    predictor = RegressionPredictor(model_type=model_type)
    
    # Preparar datos
    df_prepared = predictor.prepare_data(df, producto_nombre)
    
    if len(df_prepared) < 14:
        return {
            'error': 'Datos insuficientes. Se requieren al menos 21 días de historial.',
            'producto': producto_nombre
        }
    
    # Entrenar
    metrics = predictor.train(df_prepared)
    
    if 'error' in metrics:
        return {
            'error': metrics['error'],
            'producto': producto_nombre
        }
    
    # Predecir
    predictions = predictor.predict(df_prepared, external_data, steps=dias_prediccion)
    
    return {
        'producto': producto_nombre,
        'modelo': f'Regresión ({model_type})',
        'metricas': metrics,
        'predicciones': predictions
    }

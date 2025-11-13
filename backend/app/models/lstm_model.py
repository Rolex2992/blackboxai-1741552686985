"""
Modelo LSTM para predicciones avanzadas con variables externas
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
import warnings
warnings.filterwarnings('ignore')


class LSTMPredictor:
    """Predictor basado en LSTM para series temporales con variables externas"""
    
    def __init__(self, lookback=7, features=['cantidad', 'temperatura', 'precipitacion', 'es_evento']):
        self.lookback = lookback
        self.features = features
        self.model = None
        self.scaler_X = MinMaxScaler()
        self.scaler_y = MinMaxScaler()
        self.feature_columns = []
        
    def prepare_data(self, df, producto_nombre):
        """
        Preparar datos para LSTM con variables externas
        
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
        
        df_producto = df_producto.groupby('fecha').agg(agg_dict).reset_index()
        
        # Crear serie temporal completa
        df_producto.set_index('fecha', inplace=True)
        df_producto = df_producto.asfreq('D')
        
        # Rellenar valores faltantes
        df_producto['cantidad'] = df_producto['cantidad'].interpolate(method='linear')
        
        # Rellenar variables externas con valores por defecto
        if 'temperatura' in df_producto.columns:
            df_producto['temperatura'] = df_producto['temperatura'].fillna(df_producto['temperatura'].mean())
        else:
            df_producto['temperatura'] = 20.0  # Temperatura por defecto
            
        if 'precipitacion' in df_producto.columns:
            df_producto['precipitacion'] = df_producto['precipitacion'].fillna(0)
        else:
            df_producto['precipitacion'] = 0.0
            
        if 'es_evento' in df_producto.columns:
            df_producto['es_evento'] = df_producto['es_evento'].fillna(0)
        else:
            df_producto['es_evento'] = 0
        
        # Añadir características temporales
        df_producto['dia_semana'] = df_producto.index.dayofweek
        df_producto['dia_mes'] = df_producto.index.day
        df_producto['mes'] = df_producto.index.month
        
        return df_producto
    
    def create_sequences(self, data, target_col='cantidad'):
        """
        Crear secuencias para LSTM
        
        Args:
            data: DataFrame con todas las características
            target_col: Columna objetivo a predecir
            
        Returns:
            X, y: Arrays de secuencias
        """
        X, y = [], []
        
        # Seleccionar columnas de características
        available_features = [col for col in self.features if col in data.columns]
        self.feature_columns = available_features + ['dia_semana', 'dia_mes', 'mes']
        
        data_array = data[self.feature_columns].values
        target_array = data[target_col].values
        
        for i in range(self.lookback, len(data_array)):
            X.append(data_array[i-self.lookback:i])
            y.append(target_array[i])
        
        return np.array(X), np.array(y)
    
    def build_model(self, input_shape):
        """
        Construir arquitectura LSTM
        
        Args:
            input_shape: Forma de entrada (lookback, n_features)
            
        Returns:
            Modelo compilado
        """
        model = Sequential([
            LSTM(64, activation='relu', return_sequences=True, input_shape=input_shape),
            Dropout(0.2),
            LSTM(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])
        
        model.compile(optimizer='adam', loss='mse', metrics=['mae'])
        return model
    
    def train(self, df_prepared, epochs=50, batch_size=16, validation_split=0.2):
        """
        Entrenar modelo LSTM
        
        Args:
            df_prepared: DataFrame preparado
            epochs: Número de épocas
            batch_size: Tamaño del batch
            validation_split: Proporción de validación
            
        Returns:
            dict: Métricas de entrenamiento
        """
        # Crear secuencias
        X, y = self.create_sequences(df_prepared)
        
        if len(X) < 20:
            return {
                'error': 'Datos insuficientes para LSTM. Se requieren al menos 27 días de historial.'
            }
        
        # Normalizar datos
        X_reshaped = X.reshape(-1, X.shape[-1])
        X_scaled = self.scaler_X.fit_transform(X_reshaped)
        X_scaled = X_scaled.reshape(X.shape)
        
        y_scaled = self.scaler_y.fit_transform(y.reshape(-1, 1))
        
        # Dividir en train/test
        train_size = int(len(X_scaled) * 0.8)
        X_train, X_test = X_scaled[:train_size], X_scaled[train_size:]
        y_train, y_test = y_scaled[:train_size], y_scaled[train_size:]
        
        # Construir modelo
        self.model = self.build_model((X_train.shape[1], X_train.shape[2]))
        
        # Entrenar con early stopping
        early_stop = keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)
        
        history = self.model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=[early_stop],
            verbose=0
        )
        
        # Evaluar en test
        y_pred_scaled = self.model.predict(X_test, verbose=0)
        y_pred = self.scaler_y.inverse_transform(y_pred_scaled)
        y_test_original = self.scaler_y.inverse_transform(y_test)
        
        # Calcular métricas
        mae = mean_absolute_error(y_test_original, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test_original, y_pred))
        mape = np.mean(np.abs((y_test_original - y_pred) / (y_test_original + 1e-10))) * 100
        accuracy = 100 - mape
        
        return {
            'mae': float(mae),
            'rmse': float(rmse),
            'mape': float(mape),
            'accuracy': float(accuracy),
            'train_size': train_size,
            'test_size': len(X_test),
            'epochs_trained': len(history.history['loss'])
        }
    
    def predict(self, df_prepared, external_data=None, steps=7):
        """
        Realizar predicciones
        
        Args:
            df_prepared: DataFrame preparado con datos históricos
            external_data: DataFrame con datos externos futuros (temperatura, precipitacion, eventos)
            steps: Número de días a predecir
            
        Returns:
            list: Predicciones
        """
        if self.model is None:
            raise ValueError("Modelo no entrenado. Llama a train() primero.")
        
        predictions = []
        
        # Obtener últimos datos
        last_sequence = df_prepared[self.feature_columns].values[-self.lookback:]
        
        for step in range(steps):
            # Normalizar secuencia
            seq_reshaped = last_sequence.reshape(-1, last_sequence.shape[-1])
            seq_scaled = self.scaler_X.transform(seq_reshaped)
            seq_scaled = seq_scaled.reshape(1, self.lookback, -1)
            
            # Predecir
            pred_scaled = self.model.predict(seq_scaled, verbose=0)
            pred = self.scaler_y.inverse_transform(pred_scaled)[0, 0]
            
            # Calcular intervalo de confianza (±15% como estimación)
            conf_interval = pred * 0.15
            
            predictions.append({
                'dia': step + 1,
                'cantidad_predicha': float(max(0, pred)),
                'intervalo_min': float(max(0, pred - conf_interval)),
                'intervalo_max': float(pred + conf_interval)
            })
            
            # Actualizar secuencia para siguiente predicción
            # Usar datos externos si están disponibles
            if external_data is not None and step < len(external_data):
                next_features = external_data.iloc[step][self.feature_columns].values
            else:
                # Usar últimos valores conocidos
                next_features = last_sequence[-1].copy()
                next_features[0] = pred  # Actualizar cantidad predicha
            
            last_sequence = np.vstack([last_sequence[1:], next_features])
        
        return predictions


def predict_producto_lstm(df, producto_nombre, dias_prediccion=7, external_data=None):
    """
    Función helper para predecir un producto usando LSTM
    
    Args:
        df: DataFrame con datos históricos
        producto_nombre: Nombre del producto
        dias_prediccion: Días a predecir
        external_data: Datos externos futuros (clima, eventos)
        
    Returns:
        dict: Predicciones y métricas
    """
    predictor = LSTMPredictor()
    
    # Preparar datos
    df_prepared = predictor.prepare_data(df, producto_nombre)
    
    if len(df_prepared) < 27:
        return {
            'error': 'Datos insuficientes. Se requieren al menos 27 días de historial.',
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
    
    # Añadir fechas
    start_date = df_prepared.index[-1] + pd.Timedelta(days=1)
    for i, pred in enumerate(predictions):
        pred['fecha'] = (start_date + pd.Timedelta(days=i)).strftime('%Y-%m-%d')
    
    return {
        'producto': producto_nombre,
        'modelo': 'LSTM',
        'metricas': metrics,
        'predicciones': predictions
    }

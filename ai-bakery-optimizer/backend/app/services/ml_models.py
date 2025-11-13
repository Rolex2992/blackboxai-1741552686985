"""
Servicio de Modelos de Machine Learning para predicción de demanda
Implementa ARIMA, LSTM y Regresión Múltiple
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')

# Time Series
from statsmodels.tsa.arima.model import ARIMA
from pmdarima import auto_arima

# Deep Learning
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam

# Machine Learning
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# Prophet para series temporales con estacionalidad
from prophet import Prophet


class DemandPredictor:
    """Clase principal para predicción de demanda"""

    def __init__(self, model_type: str = "auto"):
        """
        Inicializa el predictor

        Args:
            model_type: Tipo de modelo ('arima', 'lstm', 'regression', 'prophet', 'auto')
        """
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        self.accuracy_metrics = {}

    def prepare_data(
        self,
        sales_data: pd.DataFrame,
        external_data: Optional[pd.DataFrame] = None
    ) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Prepara los datos para entrenamiento

        Args:
            sales_data: DataFrame con columnas [date, quantity]
            external_data: DataFrame opcional con variables externas

        Returns:
            Tupla de (features, target)
        """
        # Asegurar que date sea datetime
        sales_data['date'] = pd.to_datetime(sales_data['date'])
        sales_data = sales_data.sort_values('date')

        # Crear características temporales
        sales_data['day_of_week'] = sales_data['date'].dt.dayofweek
        sales_data['day_of_month'] = sales_data['date'].dt.day
        sales_data['month'] = sales_data['date'].dt.month
        sales_data['is_weekend'] = sales_data['day_of_week'].isin([5, 6]).astype(int)

        # Características de tendencia
        sales_data['trend'] = range(len(sales_data))

        # Rolling features (promedio móvil)
        sales_data['rolling_mean_7'] = sales_data['quantity'].rolling(window=7, min_periods=1).mean()
        sales_data['rolling_std_7'] = sales_data['quantity'].rolling(window=7, min_periods=1).std()
        sales_data['rolling_mean_30'] = sales_data['quantity'].rolling(window=30, min_periods=1).mean()

        # Lag features
        for lag in [1, 7, 14]:
            sales_data[f'lag_{lag}'] = sales_data['quantity'].shift(lag)

        # Combinar con datos externos si están disponibles
        if external_data is not None:
            external_data['date'] = pd.to_datetime(external_data['date'])
            sales_data = sales_data.merge(external_data, on='date', how='left')

        # Eliminar NaN
        sales_data = sales_data.fillna(method='bfill').fillna(0)

        return sales_data

    def train_arima(
        self,
        sales_data: pd.DataFrame,
        forecast_days: int = 7
    ) -> Dict:
        """
        Entrena modelo ARIMA

        Args:
            sales_data: DataFrame con ventas históricas
            forecast_days: Días a predecir

        Returns:
            Diccionario con predicciones y métricas
        """
        # Preparar serie temporal
        ts_data = sales_data.set_index('date')['quantity']

        # Auto ARIMA para encontrar mejores parámetros
        model = auto_arima(
            ts_data,
            seasonal=True,
            m=7,  # Estacionalidad semanal
            suppress_warnings=True,
            stepwise=True,
            max_p=5,
            max_q=5,
            max_d=2
        )

        self.model = model
        self.is_trained = True

        # Predicción
        forecast = model.predict(n_periods=forecast_days)
        conf_int = model.predict(n_periods=forecast_days, return_conf_int=True)[1]

        # Validación (últimos 7 días)
        train_data = ts_data[:-7]
        test_data = ts_data[-7:]

        model_validation = auto_arima(train_data, seasonal=True, m=7, suppress_warnings=True)
        predictions_validation = model_validation.predict(n_periods=7)

        mae = mean_absolute_error(test_data, predictions_validation)
        rmse = np.sqrt(mean_squared_error(test_data, predictions_validation))

        self.accuracy_metrics = {
            'mae': mae,
            'rmse': rmse,
            'accuracy': 1 - (mae / test_data.mean())
        }

        # Generar fechas futuras
        last_date = sales_data['date'].max()
        future_dates = [last_date + timedelta(days=i+1) for i in range(forecast_days)]

        return {
            'predictions': forecast.tolist(),
            'dates': future_dates,
            'confidence_lower': conf_int[:, 0].tolist(),
            'confidence_upper': conf_int[:, 1].tolist(),
            'metrics': self.accuracy_metrics,
            'model_type': 'ARIMA'
        }

    def train_lstm(
        self,
        sales_data: pd.DataFrame,
        external_data: Optional[pd.DataFrame] = None,
        forecast_days: int = 7,
        epochs: int = 50
    ) -> Dict:
        """
        Entrena modelo LSTM (Red Neuronal Recurrente)

        Args:
            sales_data: DataFrame con ventas históricas
            external_data: Variables externas opcionales
            forecast_days: Días a predecir
            epochs: Épocas de entrenamiento

        Returns:
            Diccionario con predicciones y métricas
        """
        # Preparar datos
        data = self.prepare_data(sales_data, external_data)

        # Seleccionar características
        feature_cols = [col for col in data.columns if col not in ['date', 'quantity']]

        # Normalizar datos
        scaler_X = MinMaxScaler()
        scaler_y = MinMaxScaler()

        X = scaler_X.fit_transform(data[feature_cols])
        y = scaler_y.fit_transform(data[['quantity']])

        # Crear secuencias para LSTM
        sequence_length = 7
        X_sequences = []
        y_sequences = []

        for i in range(len(X) - sequence_length):
            X_sequences.append(X[i:i+sequence_length])
            y_sequences.append(y[i+sequence_length])

        X_sequences = np.array(X_sequences)
        y_sequences = np.array(y_sequences)

        # Split train/test
        split_idx = int(len(X_sequences) * 0.8)
        X_train, X_test = X_sequences[:split_idx], X_sequences[split_idx:]
        y_train, y_test = y_sequences[:split_idx], y_sequences[split_idx:]

        # Construir modelo LSTM
        model = Sequential([
            LSTM(64, activation='relu', return_sequences=True,
                 input_shape=(sequence_length, X.shape[1])),
            Dropout(0.2),
            LSTM(32, activation='relu'),
            Dropout(0.2),
            Dense(16, activation='relu'),
            Dense(1)
        ])

        model.compile(optimizer=Adam(learning_rate=0.001), loss='mse', metrics=['mae'])

        # Entrenar
        history = model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=32,
            validation_data=(X_test, y_test),
            verbose=0
        )

        self.model = model
        self.is_trained = True

        # Predicciones de validación
        y_pred = model.predict(X_test, verbose=0)
        y_pred = scaler_y.inverse_transform(y_pred)
        y_test_original = scaler_y.inverse_transform(y_test)

        mae = mean_absolute_error(y_test_original, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test_original, y_pred))

        self.accuracy_metrics = {
            'mae': mae,
            'rmse': rmse,
            'accuracy': 1 - (mae / y_test_original.mean())
        }

        # Predicción futura
        last_sequence = X[-sequence_length:]
        predictions = []

        for _ in range(forecast_days):
            pred = model.predict(last_sequence.reshape(1, sequence_length, -1), verbose=0)
            predictions.append(pred[0, 0])

            # Actualizar secuencia (rolling forecast)
            new_row = last_sequence[-1].copy()
            last_sequence = np.vstack([last_sequence[1:], new_row])

        predictions = scaler_y.inverse_transform(np.array(predictions).reshape(-1, 1))

        # Generar fechas futuras
        last_date = sales_data['date'].max()
        future_dates = [last_date + timedelta(days=i+1) for i in range(forecast_days)]

        return {
            'predictions': predictions.flatten().tolist(),
            'dates': future_dates,
            'confidence_lower': (predictions * 0.9).flatten().tolist(),
            'confidence_upper': (predictions * 1.1).flatten().tolist(),
            'metrics': self.accuracy_metrics,
            'model_type': 'LSTM'
        }

    def train_regression(
        self,
        sales_data: pd.DataFrame,
        external_data: Optional[pd.DataFrame] = None,
        forecast_days: int = 7
    ) -> Dict:
        """
        Entrena modelo de Regresión Múltiple (Gradient Boosting)

        Args:
            sales_data: DataFrame con ventas históricas
            external_data: Variables externas opcionales
            forecast_days: Días a predecir

        Returns:
            Diccionario con predicciones y métricas
        """
        # Preparar datos
        data = self.prepare_data(sales_data, external_data)

        # Seleccionar características
        feature_cols = [col for col in data.columns if col not in ['date', 'quantity']]

        X = data[feature_cols]
        y = data['quantity']

        # Split train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, shuffle=False
        )

        # Entrenar modelo Gradient Boosting
        model = GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.1,
            max_depth=5,
            random_state=42
        )

        model.fit(X_train, y_train)

        self.model = model
        self.is_trained = True

        # Predicciones de validación
        y_pred = model.predict(X_test)

        mae = mean_absolute_error(y_test, y_pred)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        r2 = r2_score(y_test, y_pred)

        self.accuracy_metrics = {
            'mae': mae,
            'rmse': rmse,
            'r2': r2,
            'accuracy': 1 - (mae / y_test.mean())
        }

        # Feature importance
        feature_importance = dict(zip(feature_cols, model.feature_importances_))

        # Predicción futura
        last_date = sales_data['date'].max()
        future_data = []

        for i in range(forecast_days):
            future_date = last_date + timedelta(days=i+1)

            # Crear características para fecha futura
            future_row = {
                'day_of_week': future_date.weekday(),
                'day_of_month': future_date.day,
                'month': future_date.month,
                'is_weekend': int(future_date.weekday() >= 5),
                'trend': len(sales_data) + i
            }

            # Usar últimos valores para rolling features
            future_row['rolling_mean_7'] = data['quantity'].tail(7).mean()
            future_row['rolling_std_7'] = data['quantity'].tail(7).std()
            future_row['rolling_mean_30'] = data['quantity'].tail(30).mean()

            # Lags
            future_row['lag_1'] = data['quantity'].iloc[-1]
            future_row['lag_7'] = data['quantity'].iloc[-7] if len(data) >= 7 else data['quantity'].iloc[-1]
            future_row['lag_14'] = data['quantity'].iloc[-14] if len(data) >= 14 else data['quantity'].iloc[-1]

            # Variables externas (usar últimos valores si no hay datos futuros)
            if external_data is not None:
                for col in external_data.columns:
                    if col != 'date' and col in data.columns:
                        future_row[col] = data[col].iloc[-1]

            future_data.append(future_row)

        future_df = pd.DataFrame(future_data)

        # Asegurar mismo orden de columnas
        future_df = future_df[feature_cols]

        predictions = model.predict(future_df)

        # Generar fechas futuras
        future_dates = [last_date + timedelta(days=i+1) for i in range(forecast_days)]

        return {
            'predictions': predictions.tolist(),
            'dates': future_dates,
            'confidence_lower': (predictions * 0.85).tolist(),
            'confidence_upper': (predictions * 1.15).tolist(),
            'metrics': self.accuracy_metrics,
            'feature_importance': feature_importance,
            'model_type': 'Gradient Boosting Regression'
        }

    def auto_select_model(
        self,
        sales_data: pd.DataFrame,
        external_data: Optional[pd.DataFrame] = None,
        forecast_days: int = 7
    ) -> Dict:
        """
        Selecciona automáticamente el mejor modelo basado en los datos

        Args:
            sales_data: DataFrame con ventas históricas
            external_data: Variables externas opcionales
            forecast_days: Días a predecir

        Returns:
            Diccionario con predicciones del mejor modelo
        """
        results = []

        # Probar ARIMA (rápido, bueno para datos simples)
        try:
            arima_result = self.train_arima(sales_data, forecast_days)
            results.append(('ARIMA', arima_result))
        except Exception as e:
            print(f"Error en ARIMA: {e}")

        # Probar Regresión (bueno con variables externas)
        try:
            regression_result = self.train_regression(sales_data, external_data, forecast_days)
            results.append(('Regression', regression_result))
        except Exception as e:
            print(f"Error en Regresión: {e}")

        # Si hay suficientes datos, probar LSTM
        if len(sales_data) >= 60:
            try:
                lstm_result = self.train_lstm(sales_data, external_data, forecast_days, epochs=30)
                results.append(('LSTM', lstm_result))
            except Exception as e:
                print(f"Error en LSTM: {e}")

        # Seleccionar el mejor modelo por MAE
        best_model = min(results, key=lambda x: x[1]['metrics']['mae'])

        return {
            **best_model[1],
            'selected_model': best_model[0],
            'all_models_tested': [r[0] for r in results]
        }

"""
Modelos de Predicción y Alertas
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, Date, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.database import Base


class Prediction(Base):
    """Modelo de predicción de demanda"""

    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)

    # Relación con usuario
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="predictions")

    # Información de la predicción
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    prediction_date = Column(Date, nullable=False, index=True)
    predicted_quantity = Column(Float, nullable=False)
    confidence_interval_lower = Column(Float, nullable=True)
    confidence_interval_upper = Column(Float, nullable=True)

    # Modelo utilizado
    model_type = Column(String(50))  # ARIMA, LSTM, REGRESSION
    model_version = Column(String(50))
    accuracy_score = Column(Float, nullable=True)  # MAE, RMSE, etc.

    # Factores externos considerados
    temperature = Column(Float, nullable=True)
    precipitation = Column(Float, nullable=True)
    is_holiday = Column(Boolean, default=False)
    is_weekend = Column(Boolean, default=False)
    local_events = Column(Text, nullable=True)

    # Metadata del modelo
    training_data_points = Column(Integer)
    feature_importance = Column(JSON, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Prediction {self.product_id} on {self.prediction_date}>"


class Alert(Base):
    """Modelo de alertas y notificaciones"""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)

    # Relación con usuario
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="alerts")

    # Información de la alerta
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)

    alert_type = Column(String(50))  # LOW_STOCK, HIGH_DEMAND, WASTE_RISK, etc.
    severity = Column(String(20))  # LOW, MEDIUM, HIGH, CRITICAL
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)

    # Datos relacionados
    current_value = Column(Float, nullable=True)
    threshold_value = Column(Float, nullable=True)
    recommended_action = Column(Text, nullable=True)

    # Estado
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<Alert {self.alert_type}: {self.title}>"


class ExternalData(Base):
    """Modelo para almacenar datos externos (clima, eventos)"""

    __tablename__ = "external_data"

    id = Column(Integer, primary_key=True, index=True)

    # Ubicación
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    city = Column(String(100))
    latitude = Column(Float)
    longitude = Column(Float)

    # Fecha
    data_date = Column(Date, nullable=False, index=True)

    # Datos climáticos
    temperature = Column(Float, nullable=True)
    feels_like = Column(Float, nullable=True)
    humidity = Column(Float, nullable=True)
    precipitation = Column(Float, nullable=True)
    weather_condition = Column(String(100), nullable=True)

    # Eventos locales
    is_holiday = Column(Boolean, default=False)
    holiday_name = Column(String(255), nullable=True)
    local_events = Column(JSON, nullable=True)  # Lista de eventos

    # Metadata
    data_source = Column(String(50))  # openweather, google_calendar, manual
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<ExternalData {self.city} on {self.data_date}>"


class IoTSensor(Base):
    """Modelo para datos de sensores IoT"""

    __tablename__ = "iot_sensors"

    id = Column(Integer, primary_key=True, index=True)

    # Relación
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)

    # Información del sensor
    sensor_id = Column(String(100), unique=True, nullable=False)
    sensor_type = Column(String(50))  # temperature, humidity, motion, etc.
    location = Column(String(100))  # horno, almacén, vitrina, etc.

    # Datos del sensor
    value = Column(Float, nullable=False)
    unit = Column(String(20))  # °C, %, etc.
    timestamp = Column(DateTime(timezone=True), nullable=False)

    # Estado
    is_active = Column(Boolean, default=True)
    battery_level = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<IoTSensor {self.sensor_id}: {self.value}{self.unit}>"

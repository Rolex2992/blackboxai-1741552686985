"""
Modelo de Usuario
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.database import Base


class User(Base):
    """Modelo de usuario del sistema"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255))
    phone = Column(String(20))

    # Roles y permisos
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)

    # Información de la panadería
    bakery_name = Column(String(255))
    bakery_address = Column(Text)
    bakery_timezone = Column(String(50), default="America/Mexico_City")

    # API Keys externas (encriptadas)
    openweather_api_key = Column(String(255), nullable=True)
    google_calendar_token = Column(Text, nullable=True)

    # Configuración MQTT
    mqtt_enabled = Column(Boolean, default=False)
    mqtt_config = Column(Text, nullable=True)  # JSON encriptado

    # Configuración de alertas
    email_alerts_enabled = Column(Boolean, default=True)
    push_alerts_enabled = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    # Relaciones
    bakeries = relationship("Bakery", back_populates="owner", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="user", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email}>"

"""
Configuración de la base de datos SQLite
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime

DATABASE_URL = "sqlite:///./panaderia_ia.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Panaderia(Base):
    """Modelo de Panadería"""
    __tablename__ = "panaderias"
    
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    ubicacion = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    ventas = relationship("Venta", back_populates="panaderia")
    productos = relationship("Producto", back_populates="panaderia")
    alertas = relationship("Alerta", back_populates="panaderia")


class Producto(Base):
    """Modelo de Producto"""
    __tablename__ = "productos"
    
    id = Column(Integer, primary_key=True, index=True)
    panaderia_id = Column(Integer, ForeignKey("panaderias.id"))
    nombre = Column(String, index=True)
    categoria = Column(String)
    umbral_minimo = Column(Integer, default=10)
    umbral_maximo = Column(Integer, default=100)
    precio = Column(Float)
    
    panaderia = relationship("Panaderia", back_populates="productos")
    ventas = relationship("Venta", back_populates="producto")


class Venta(Base):
    """Modelo de Venta"""
    __tablename__ = "ventas"
    
    id = Column(Integer, primary_key=True, index=True)
    panaderia_id = Column(Integer, ForeignKey("panaderias.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    fecha = Column(DateTime, index=True)
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    temperatura = Column(Float, nullable=True)
    precipitacion = Column(Float, nullable=True)
    es_evento = Column(Integer, default=0)
    
    panaderia = relationship("Panaderia", back_populates="ventas")
    producto = relationship("Producto", back_populates="ventas")


class Prediccion(Base):
    """Modelo de Predicción"""
    __tablename__ = "predicciones"
    
    id = Column(Integer, primary_key=True, index=True)
    panaderia_id = Column(Integer, ForeignKey("panaderias.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    fecha_prediccion = Column(DateTime)
    cantidad_predicha = Column(Float)
    intervalo_confianza_min = Column(Float)
    intervalo_confianza_max = Column(Float)
    modelo_usado = Column(String)
    mae = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class Alerta(Base):
    """Modelo de Alerta"""
    __tablename__ = "alertas"
    
    id = Column(Integer, primary_key=True, index=True)
    panaderia_id = Column(Integer, ForeignKey("panaderias.id"))
    tipo = Column(String)  # sobrestock, faltante, clima, evento
    mensaje = Column(Text)
    prioridad = Column(String)  # baja, media, alta
    leida = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    panaderia = relationship("Panaderia", back_populates="alertas")


def get_db():
    """Obtener sesión de base de datos"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Inicializar base de datos"""
    Base.metadata.create_all(bind=engine)

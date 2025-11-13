"""
Modelos de Panadería, Productos y Ventas
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean, Date
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.database import Base


class Bakery(Base):
    """Modelo de panadería/sucursal"""

    __tablename__ = "bakeries"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    address = Column(Text)
    city = Column(String(100))
    state = Column(String(100))
    country = Column(String(100))
    postal_code = Column(String(20))
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    timezone = Column(String(50), default="America/Mexico_City")

    # Relación con usuario propietario
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    owner = relationship("User", back_populates="bakeries")

    # Configuración
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relaciones
    products = relationship("Product", back_populates="bakery", cascade="all, delete-orphan")
    sales = relationship("Sale", back_populates="bakery", cascade="all, delete-orphan")
    inventory = relationship("Inventory", back_populates="bakery", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Bakery {self.name}>"


class Product(Base):
    """Modelo de producto"""

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    category = Column(String(100))  # pan, pastel, bollo, galleta, etc.
    description = Column(Text)
    sku = Column(String(50), unique=True)
    price = Column(Float, nullable=False)
    cost = Column(Float, nullable=True)  # Costo de producción
    unit = Column(String(20), default="unidad")  # unidad, kg, docena, etc.

    # Información de perecibilidad
    shelf_life_hours = Column(Integer, default=24)  # Vida útil en horas
    storage_temperature = Column(Float, nullable=True)  # Temperatura óptima

    # Relación con panadería
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    bakery = relationship("Bakery", back_populates="products")

    # Estado
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relaciones
    sales = relationship("Sale", back_populates="product")
    inventory = relationship("Inventory", back_populates="product")

    def __repr__(self):
        return f"<Product {self.name}>"


class Sale(Base):
    """Modelo de venta histórica"""

    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)

    # Relaciones
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    bakery = relationship("Bakery", back_populates="sales")

    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    product = relationship("Product", back_populates="sales")

    # Datos de venta
    sale_date = Column(Date, nullable=False, index=True)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)

    # Información adicional
    day_of_week = Column(Integer)  # 0=Lunes, 6=Domingo
    is_weekend = Column(Boolean, default=False)
    is_holiday = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<Sale {self.product_id} on {self.sale_date}>"


class Inventory(Base):
    """Modelo de inventario actual"""

    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)

    # Relaciones
    bakery_id = Column(Integer, ForeignKey("bakeries.id"), nullable=False)
    bakery = relationship("Bakery", back_populates="inventory")

    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    product = relationship("Product", back_populates="inventory")

    # Datos de inventario
    quantity = Column(Float, nullable=False, default=0)
    min_stock = Column(Float, default=0)  # Stock mínimo
    max_stock = Column(Float, nullable=True)  # Stock máximo

    # Timestamps
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Inventory {self.product_id}: {self.quantity}>"

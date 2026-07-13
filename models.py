from sqlalchemy import Column, Integer, String, DateTime, Date, ForeignKey, func, Boolean
from sqlalchemy.orm import relationship
from database import Base

class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, index=True, autoincrement=True)
    dni = Column(String(20), unique=True, index=True, nullable=False)
    responsable = Column(String(255), nullable=False)
    area = Column(String(100), nullable=False)

    # Relación uno-a-muchos con movimientos
    movimientos = relationship("MovimientoHistorial", back_populates="usuario")


class Equipo(Base):
    __tablename__ = "equipos"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    cod_interno = Column(String(50), unique=True, index=True, nullable=False)
    empresa_compra = Column(String(100), nullable=False)
    equipo = Column(String(100), nullable=False)
    linea = Column(String(50), nullable=False)
    marca = Column(String(50), nullable=False)
    modelo = Column(String(100), nullable=False)
    serie = Column(String(100), unique=True, index=True, nullable=False)
    det_procesador = Column(String(100), nullable=False)
    ram = Column(String(50), nullable=False)
    disco = Column(String(50), nullable=False)
    serie_cargador = Column(String(100), nullable=False)
    fecha_compra = Column(Date, nullable=True)
    estado = Column(String(50), nullable=False) # Estado operativo (En Stock, Entregado, etc. / Inoperativo, Robada, Venta)
    estado_fisico = Column(String(50), nullable=False, default="Operativo") # Estado físico (Operativo, Inoperativo, Robada, Venta)
    tipo = Column(String(50), nullable=False)
    
    # Columna helper para ubicación física actual
    ubicacion = Column(String(200), nullable=True)

    # Relación uno-a-muchos con movimientos
    movimientos = relationship("MovimientoHistorial", back_populates="equipo", cascade="all, delete-orphan")


class MovimientoHistorial(Base):
    __tablename__ = "movimientos"

    id_mov = Column(Integer, primary_key=True, index=True, autoincrement=True)
    equipo_id = Column(Integer, ForeignKey("equipos.id", ondelete="CASCADE"), nullable=False)
    usuario_id = Column(Integer, ForeignKey("usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    licencia_o = Column(String(100), nullable=True)
    licencia_a = Column(String(100), nullable=True)
    antivirus = Column(String(100), nullable=True)
    ubicacion = Column(String(200), nullable=False)
    fecha = Column(DateTime, server_default=func.now(), nullable=False)
    tipo_movimiento = Column(String(50), nullable=False)
    comentarios = Column(String(500), nullable=True)
    
    # Columnas de control de accesorios y soporte
    cargador = Column(Boolean, default=False, nullable=False)
    mochila = Column(Boolean, default=False, nullable=False)
    mouse = Column(Boolean, default=False, nullable=False)
    estado_estetico = Column(String(255), nullable=True)

    # Relaciones
    equipo = relationship("Equipo", back_populates="movimientos")
    usuario = relationship("Usuario", back_populates="movimientos")


class Area(Base):
    __tablename__ = "areas"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nombre = Column(String(100), unique=True, index=True, nullable=False)

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Literal
from datetime import date, datetime
import re

# ================= AREA SCHEMAS =================
class AreaCreate(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=100, description="Nombre único del área")

class AreaResponse(BaseModel):
    id: int
    nombre: str

    class Config:
        from_attributes = True


# ================= USER SCHEMAS =================
class UsuarioBase(BaseModel):
    dni: str = Field(..., description="DNI único de la persona")
    responsable: str = Field(..., description="Nombre completo de la persona responsable")
    area: str = Field(..., description="Área o departamento al que pertenece")

class UsuarioCreate(UsuarioBase):
    pass

class UsuarioUpdate(BaseModel):
    responsable: str = Field(..., description="Nombre completo de la persona responsable")
    area: str = Field(..., description="Área o departamento al que pertenece")

class UsuarioResponse(UsuarioBase):
    id_usuario: int

    class Config:
        from_attributes = True


# ================= EQUIPO SCHEMAS =================
class EquipoBase(BaseModel):
    cod_interno: str = Field(..., description="Código de barras interno único")
    empresa_compra: str = Field(..., description="Empresa que realiza la compra")
    equipo: str = Field(..., description="Nombre/descripción corta del dispositivo")
    linea: str = Field(..., description="Línea de equipo (ej: Comercial, Corporativa)")
    marca: str = Field(..., description="Marca del fabricante")
    modelo: str = Field(..., description="Modelo comercial del fabricante")
    serie: str = Field(..., description="Número de serie único del fabricante")
    det_procesador: str = Field(..., description="Detalles del procesador")
    ram: str = Field(..., description="Capacidad de memoria RAM (ej: 16GB)")
    disco: str = Field(..., description="Capacidad y tipo de almacenamiento (ej: 512GB SSD)")
    serie_cargador: str = Field(..., description="Número de serie del cargador")
    fecha_compra: Optional[date] = Field(None, description="Fecha de adquisición de equipo")
    estado: Literal["En Stock", "Entregado", "Devuelto", "En Soporte Técnico", "Baja", "Operativo", "Inoperativo", "Robada", "Venta"] = Field("En Stock", description="Estado operativo actual del equipo")
    estado_fisico: Literal["Operativo", "Inoperativo", "Robada", "Venta"] = Field("Operativo", description="Estado físico del equipo")
    tipo: str = Field(..., description="Tipo de dispositivo (ej: Laptop, Desktop)")
    ubicacion: Optional[str] = Field(None, description="Ubicación física actual del equipo")

    @field_validator("serie", mode="before")
    @classmethod
    def clean_serie(cls, v: str) -> str:
        if not isinstance(v, str):
            raise ValueError("La serie debe ser una cadena de texto.")
        # Limpieza de espacios y mayúsculas
        cleaned = v.strip().upper()
        if not cleaned:
            raise ValueError("La serie no puede estar vacía.")
        # Bloquear caracteres raros (permitir A-Z, 0-9, guiones y guiones bajos)
        if not re.match(r"^[A-Z0-9\-_]+$", cleaned):
            raise ValueError(
                "La serie contiene caracteres no permitidos. "
                "Solo se permiten letras, números, guiones (-) y guiones bajos (_)."
            )
        return cleaned


class EquipoCreate(EquipoBase):
    # Alta de equipo pura, no requiere campos de movimientos
    pass


class EquipoUpdate(BaseModel):
    empresa_compra: Optional[str] = None
    equipo: Optional[str] = None
    linea: Optional[str] = None
    marca: Optional[str] = None
    modelo: Optional[str] = None
    det_procesador: Optional[str] = None
    ram: Optional[str] = None
    disco: Optional[str] = None
    serie_cargador: Optional[str] = None
    fecha_compra: Optional[date] = None
    estado_fisico: Optional[Literal["Operativo", "Inoperativo", "Robada", "Venta"]] = None
    tipo: Optional[str] = None


class EquipoResponse(EquipoBase):
    id: int
    responsable_actual: Optional[str] = None
    usuario_id_actual: Optional[int] = None

    class Config:
        from_attributes = True


# ================= MOVIMIENTO SCHEMAS =================
class MovimientoHistorialCreate(BaseModel):
    equipo_id: int = Field(..., description="ID del equipo a mover")
    usuario_id: Optional[int] = Field(None, description="ID del usuario receptor (requerido para Entregado, automático para En Stock/Devuelto/Soporte)")
    licencia_o: Optional[Literal[
        "365-BUSS", "365-STAN", "365-STAN/POW-BI", "365-STAN/EXCH-ARCH", "SLC", 
        "365-STAN/POW-BI/EXCH-ARCH", "EXCH-ARCH", "EXCH-ONL", "365-BUSS/POW-BI", 
        "POW-BI", "POW-BI-PRO", "365-BUSS-SOSERTI", "365-STAN/PROJECT PLN3", 
        "365-BUSS/PROJECT PLN3", "", None
    ]] = Field(None, description="Licencia de Office asignada")
    licencia_a: Optional[Literal["WIN 11 PRO", "WIN 10 PRO", "MacOS", "", None]] = Field(None, description="Licencia de SO o activación")
    antivirus: Optional[Literal["SOPHOS", "WIN DEFENDER", "SIN LICENCIA", "", None]] = Field(None, description="Software antivirus instalado")
    ubicacion: str = Field(..., description="Nueva ubicación física del equipo")
    tipo_movimiento: Literal["En Stock", "Entregado", "Devuelto", "En Soporte Técnico"] = Field(..., description="Tipo de movimiento y nuevo estado")
    comentarios: Optional[str] = Field(None, description="Comentarios adicionales")
    
    # Campos de control de accesorios
    cargador: bool = Field(False, description="¿Se entrega/devuelve con cargador?")
    mochila: bool = Field(False, description="¿Se entrega/devuelve con mochila?")
    mouse: bool = Field(False, description="¿Se entrega/devuelve con mouse?")
    estado_estetico: Optional[str] = Field(None, description="Observaciones del estado estético del equipo")


class MovimientoHistorialResponse(BaseModel):
    id_mov: int
    equipo_id: int
    usuario_id: Optional[int]
    licencia_o: Optional[str]
    licencia_a: Optional[str]
    antivirus: Optional[str]
    ubicacion: str
    fecha: datetime
    tipo_movimiento: str
    comentarios: Optional[str]
    
    # Campos de control de accesorios
    cargador: bool
    mochila: bool
    mouse: bool
    estado_estetico: Optional[str]

    class Config:
        from_attributes = True


class EquipoDetailResponse(EquipoResponse):
    movimientos: List[MovimientoHistorialResponse] = []

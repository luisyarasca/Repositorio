from fastapi import FastAPI, Depends, HTTPException, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List, Optional

import models
import schemas
from database import engine, get_db

# Crear las tablas en la base de datos SQL Server al iniciar
models.Base.metadata.create_all(bind=engine)

# Inyectar datos por defecto al iniciar (usuario custodio, proveedor de soporte y área Almacén TI)
def asegurar_datos_por_defecto():
    from database import SessionLocal
    db = SessionLocal()
    try:
        # 1. Asegurar Almacén Custodio
        custodio = db.query(models.Usuario).filter(
            models.Usuario.dni == "SOPORTE_TI_AES"
        ).first()
        if not custodio:
            custodio = models.Usuario(
                dni="SOPORTE_TI_AES",
                responsable="SOPORTE TI AES",
                area="ALMACEN TI"
            )
            db.add(custodio)
            db.commit()
            print("--- Usuario custodio 'SOPORTE TI AES' creado exitosamente ---")
            
        # 2. Asegurar Proveedor Soporte Externo
        proveedor = db.query(models.Usuario).filter(
            models.Usuario.dni == "SOPORTE_EXTERNO"
        ).first()
        if not proveedor:
            proveedor = models.Usuario(
                dni="SOPORTE_EXTERNO",
                responsable="PROVEEDOR SOPORTE EXTERNO",
                area="SOPORTE EXTERNO"
            )
            db.add(proveedor)
            db.commit()
            print("--- Proveedor 'PROVEEDOR SOPORTE EXTERNO' creado exitosamente ---")

        # 3. Asegurar Área por defecto "Almacén TI"
        area_almacen = db.query(models.Area).filter(
            models.Area.nombre == "Almacén TI"
        ).first()
        if not area_almacen:
            area_almacen = models.Area(nombre="Almacén TI")
            db.add(area_almacen)
            db.commit()
            print("--- Área 'Almacén TI' creada exitosamente ---")

    except Exception as e:
        print(f"Error al inicializar datos por defecto: {e}")
    finally:
        db.close()

asegurar_datos_por_defecto()

app = FastAPI(
    title="Sistema de Inventario Express de TI - Modular",
    description="API desacoplada para control de hardware y asignación express de movimientos.",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Helper para cargar el responsable actual del equipo
def set_equipo_owner(eq: models.Equipo, db: Session):
    ultimo_mov = db.query(models.MovimientoHistorial).filter(
        models.MovimientoHistorial.equipo_id == eq.id
    ).order_by(models.MovimientoHistorial.fecha.desc(), models.MovimientoHistorial.id_mov.desc()).first()
    
    if ultimo_mov and ultimo_mov.usuario_id:
        usuario = db.query(models.Usuario).filter(models.Usuario.id_usuario == ultimo_mov.usuario_id).first()
        if usuario:
            eq.responsable_actual = usuario.responsable
            eq.usuario_id_actual = usuario.id_usuario
        else:
            eq.responsable_actual = "N/A"
            eq.usuario_id_actual = None
    else:
        eq.responsable_actual = "Sin movimientos"
        eq.usuario_id_actual = None

@app.get("/", response_class=FileResponse)
def read_index():
    return FileResponse("index.html")

@app.get("/registros", response_class=FileResponse)
def read_registros():
    return FileResponse("registros.html")


# ================= ENDPOINTS DE USUARIOS =================

@app.post("/usuarios", response_model=schemas.UsuarioResponse, status_code=status.HTTP_201_CREATED)
def crear_usuario(usuario_in: schemas.UsuarioCreate, db: Session = Depends(get_db)):
    # Validar si el DNI ya existe
    db_existente = db.query(models.Usuario).filter(models.Usuario.dni == usuario_in.dni.strip()).first()
    if db_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El DNI '{usuario_in.dni}' ya se encuentra registrado."
        )
    
    nuevo_usuario = models.Usuario(
        dni=usuario_in.dni.strip(),
        responsable=usuario_in.responsable.strip(),
        area=usuario_in.area.strip()
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

@app.get("/usuarios", response_model=List[schemas.UsuarioResponse])
def listar_usuarios(db: Session = Depends(get_db)):
    return db.query(models.Usuario).all()

@app.get("/usuarios/dni/{dni}", response_model=schemas.UsuarioResponse)
def buscar_usuario_por_dni(dni: str, db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.dni == dni.strip()).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con DNI {dni} no encontrado."
        )
    return usuario

@app.put("/usuarios/{id_usuario}", response_model=schemas.UsuarioResponse)
def actualizar_usuario(id_usuario: int, usuario_up: schemas.UsuarioUpdate, db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.id_usuario == id_usuario).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con ID {id_usuario} no encontrado."
        )
    if usuario.dni in ["SOPORTE_TI_AES", "SOPORTE_EXTERNO"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pueden editar los usuarios custodios del sistema."
        )
    usuario.responsable = usuario_up.responsable.strip()
    usuario.area = usuario_up.area.strip()
    try:
        db.commit()
        db.refresh(usuario)
        return usuario
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al actualizar el colaborador: {str(e)}"
        )


# ================= ENDPOINTS DE ÁREAS =================

@app.post("/areas", response_model=schemas.AreaResponse, status_code=status.HTTP_201_CREATED)
def crear_area(area_in: schemas.AreaCreate, db: Session = Depends(get_db)):
    db_existente = db.query(models.Area).filter(models.Area.nombre == area_in.nombre.strip()).first()
    if db_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El área '{area_in.nombre}' ya se encuentra registrada."
        )
    
    nueva_area = models.Area(nombre=area_in.nombre.strip())
    try:
        db.add(nueva_area)
        db.commit()
        db.refresh(nueva_area)
        return nueva_area
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al registrar el área: {str(e)}"
        )

@app.get("/areas", response_model=List[schemas.AreaResponse])
def listar_areas(db: Session = Depends(get_db)):
    return db.query(models.Area).all()

@app.delete("/areas/{id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_area(id: int, db: Session = Depends(get_db)):
    area = db.query(models.Area).filter(models.Area.id == id).first()
    if not area:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Área no encontrada"
        )
    if area.nombre == "Almacén TI":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el área fija 'Almacén TI' por ser requerida por la lógica logística."
        )
    try:
        db.delete(area)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar el área: {str(e)}"
        )


# ================= ENDPOINTS DE EQUIPOS =================

@app.post("/equipos", response_model=schemas.EquipoResponse, status_code=status.HTTP_201_CREATED)
def crear_equipo(equipo_in: schemas.EquipoCreate, db: Session = Depends(get_db)):
    # 1. Validar unicidad de serie (ya sanitizada por Pydantic) y cod_interno
    equipo_por_serie = db.query(models.Equipo).filter(models.Equipo.serie == equipo_in.serie).first()
    if equipo_por_serie:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"La serie '{equipo_in.serie}' ya se encuentra registrada."
        )
        
    equipo_por_cod = db.query(models.Equipo).filter(models.Equipo.cod_interno == equipo_in.cod_interno).first()
    if equipo_por_cod:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El código interno '{equipo_in.cod_interno}' ya se encuentra registrado."
        )

    # 2. Registrar equipo de forma Pura (sin insertar nada en movimientos)
    try:
        nuevo_equipo = models.Equipo(
            cod_interno=equipo_in.cod_interno,
            empresa_compra=equipo_in.empresa_compra,
            equipo=equipo_in.equipo,
            linea=equipo_in.linea,
            marca=equipo_in.marca,
            modelo=equipo_in.modelo,
            serie=equipo_in.serie,
            det_procesador=equipo_in.det_procesador,
            ram=equipo_in.ram,
            disco=equipo_in.disco,
            serie_cargador=equipo_in.serie_cargador,
            fecha_compra=equipo_in.fecha_compra,
            estado="En Stock", # Obligatorio por defecto
            estado_fisico="Operativo", # Obligatorio por defecto
            tipo=equipo_in.tipo,
            ubicacion=equipo_in.ubicacion if equipo_in.ubicacion else "Almacén"
        )
        db.add(nuevo_equipo)
        db.commit()
        db.refresh(nuevo_equipo)
        
        set_equipo_owner(nuevo_equipo, db)
        return nuevo_equipo

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al registrar el equipo: {str(e)}"
        )

@app.put("/equipos/{id}", response_model=schemas.EquipoResponse)
def actualizar_equipo(id: int, equipo_up: schemas.EquipoUpdate, db: Session = Depends(get_db)):
    equipo = db.query(models.Equipo).filter(models.Equipo.id == id).first()
    if not equipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipo con ID {id} no encontrado."
        )
    
    # Actualizar solo los campos que vengan en la petición
    update_data = equipo_up.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(equipo, key, value)
        
    # Regla inteligente: si se cambia el estado físico a Robada, Inoperativo o Venta,
    # el estado operativo pasa automáticamente a 'Baja' para sacarlo de circulación
    if "estado_fisico" in update_data:
        new_status = update_data["estado_fisico"]
        if new_status in ["Inoperativo", "Robada", "Venta"]:
            equipo.estado = "Baja"
        elif new_status == "Operativo" and equipo.estado == "Baja":
            equipo.estado = "En Stock"
        
    try:
        db.commit()
        db.refresh(equipo)
        set_equipo_owner(equipo, db)
        return equipo
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al actualizar el equipo: {str(e)}"
        )

@app.get("/equipos", response_model=List[schemas.EquipoResponse])
def listar_equipos(db: Session = Depends(get_db)):
    equipos = db.query(models.Equipo).all()
    for eq in equipos:
        set_equipo_owner(eq, db)
    return equipos

@app.get("/equipos/{id}", response_model=schemas.EquipoDetailResponse)
def obtener_equipo(id: int, db: Session = Depends(get_db)):
    equipo = db.query(models.Equipo).filter(models.Equipo.id == id).first()
    if not equipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipo con ID {id} no encontrado."
        )
    set_equipo_owner(equipo, db)
    return equipo

@app.get("/equipos/buscar/{query}", response_model=schemas.EquipoResponse)
def buscar_equipo_por_query(query: str, db: Session = Depends(get_db)):
    cleaned_query = query.strip().upper()
    equipo = db.query(models.Equipo).filter(
        (models.Equipo.serie == cleaned_query) | (models.Equipo.cod_interno == cleaned_query)
    ).first()
    if not equipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipo con serie o código interno '{query}' no encontrado."
        )
    set_equipo_owner(equipo, db)
    return equipo


# ================= ENDPOINTS DE MOVIMIENTOS =================

@app.post("/movimientos", response_model=schemas.MovimientoHistorialResponse, status_code=status.HTTP_201_CREATED)
def registrar_movimiento(mov_in: schemas.MovimientoHistorialCreate, db: Session = Depends(get_db)):
    # 1. Validar existencia del equipo
    equipo = db.query(models.Equipo).filter(models.Equipo.id == mov_in.equipo_id).first()
    if not equipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipo con ID {mov_in.equipo_id} no encontrado."
        )

    # Validación de consistencia transaccional: evitar doble entrega consecutiva
    if equipo.estado == "Entregado" and mov_in.tipo_movimiento == "Entregado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El activo ya se encuentra entregado. Debe registrar una devolución primero"
        )

    # 2. Lógica de asignación de usuario basada en el tipo de movimiento
    final_usuario_id = None
    
    if mov_in.tipo_movimiento in ["En Stock", "Devuelto"]:
        # Se asocia automáticamente al usuario custodio "SOPORTE TI AES"
        custodio = db.query(models.Usuario).filter(models.Usuario.dni == "SOPORTE_TI_AES").first()
        if not custodio:
            custodio = models.Usuario(
                dni="SOPORTE_TI_AES",
                responsable="SOPORTE TI AES",
                area="ALMACEN TI"
            )
            db.add(custodio)
            db.flush()
        final_usuario_id = custodio.id_usuario
        
    elif mov_in.tipo_movimiento == "En Soporte Técnico":
        # Se asocia automáticamente al proveedor externo "PROVEEDOR SOPORTE EXTERNO"
        proveedor = db.query(models.Usuario).filter(models.Usuario.dni == "SOPORTE_EXTERNO").first()
        if not proveedor:
            proveedor = models.Usuario(
                dni="SOPORTE_EXTERNO",
                responsable="PROVEEDOR SOPORTE EXTERNO",
                area="SOPORTE EXTERNO"
            )
            db.add(proveedor)
            db.flush()
        final_usuario_id = proveedor.id_usuario
        
    elif mov_in.tipo_movimiento == "Entregado":
        # Requiere el usuario_id del colaborador receptor
        if not mov_in.usuario_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Se requiere un 'usuario_id' para registrar un movimiento de tipo 'Entregado'."
            )
        colaborador = db.query(models.Usuario).filter(models.Usuario.id_usuario == mov_in.usuario_id).first()
        if not colaborador:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El colaborador con ID {mov_in.usuario_id} no existe."
            )
        final_usuario_id = colaborador.id_usuario

    try:
        # 3. Actualizar la ubicación y el estado en el equipo
        equipo.estado = mov_in.tipo_movimiento
        equipo.ubicacion = mov_in.ubicacion

        # 4. Insertar el movimiento en el historial de forma atómica
        nuevo_movimiento = models.MovimientoHistorial(
            equipo_id=mov_in.equipo_id,
            usuario_id=final_usuario_id,
            licencia_o=mov_in.licencia_o,
            licencia_a=mov_in.licencia_a,
            antivirus=mov_in.antivirus,
            ubicacion=mov_in.ubicacion,
            tipo_movimiento=mov_in.tipo_movimiento,
            comentarios=mov_in.comentarios,
            # Guardar control de accesorios y soporte
            cargador=mov_in.cargador,
            mochila=mov_in.mochila,
            mouse=mov_in.mouse,
            estado_estetico=mov_in.estado_estetico
        )
        db.add(nuevo_movimiento)
        
        db.commit()
        db.refresh(nuevo_movimiento)
        return nuevo_movimiento

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al procesar el movimiento: {str(e)}"
        )


# ================= ENDPOINTS DE ELIMINACIÓN =================

@app.delete("/equipos/{id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_equipo(id: int, db: Session = Depends(get_db)):
    equipo = db.query(models.Equipo).filter(models.Equipo.id == id).first()
    if not equipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Equipo con ID {id} no encontrado."
        )
    try:
        db.delete(equipo)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el equipo porque cuenta con un historial de movimientos activo."
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar equipo: {str(e)}"
        )

@app.delete("/usuarios/{id_usuario}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(id_usuario: int, db: Session = Depends(get_db)):
    usuario = db.query(models.Usuario).filter(models.Usuario.id_usuario == id_usuario).first()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Usuario con ID {id_usuario} no encontrado."
        )
    # Bloquear eliminación de custodio predeterminado
    if usuario.dni == "SOPORTE_TI_AES":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el usuario custodio de soporte predeterminado."
        )
    try:
        db.delete(usuario)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede eliminar el colaborador porque cuenta con asignaciones o movimientos activos."
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al eliminar colaborador: {str(e)}"
        )

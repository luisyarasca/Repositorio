# Arquitectura de Flujo y Manual del Sistema de Inventario Express de TI

Este documento describe de manera exhaustiva el flujo de datos, la estructura de las vistas del frontend y los endpoints activos que componen el Sistema de Inventario Express de TI para AES Perú.

---

## 1. Ciclo de Vida del Activo (Data Flow)

El sistema opera bajo un modelo modular donde la creación del equipo técnico y la auditoría de sus movimientos están desacopladas en el alta, unificándose dinámicamente en el tiempo de ejecución.

### Inyección de Arranque: El Custodio Predeterminado
Al iniciar el servicio en `main.py`, la aplicación verifica la existencia de un usuario de control con DNI `SOPORTE_TI_AES`. Si no se encuentra en SQL Server, la API lo registra de manera automática:
*   **ID**: 1 (Autoincremental)
*   **DNI**: `SOPORTE_TI_AES`
*   **Responsable**: `SOPORTE TI AES`
*   **Área**: `ALMACEN TI`

---

### Camino A: Alta Pura de Hardware (Catálogo)
Cuando se registra una laptop nueva desde la interfaz web, el flujo de datos es puramente técnico y transaccional:

1.  **Envío del Cliente**: El frontend (en `registros.html`) envía una petición `POST /equipos` con los 16 campos técnicos (incluyendo número de serie sanitizado en mayúsculas, código interno, modelo, procesador, etc.).
2.  **Validación de Unicidad**: El backend consulta en SQL Server si el número de serie (`serie`) o el código interno (`cod_interno`) ya existen en la tabla `equipos`. Si ya existen, detiene la operación y lanza un error `400 Bad Request`.
3.  **Inserción en la Tabla `equipos`**: Si pasa la validación, se inserta una fila en la tabla `equipos` con su `estado` inicial (por defecto `"En Stock"`) y su `ubicacion` inicial.
4.  **Desacoplamiento Completo**: **No** se inserta ninguna fila en la tabla `movimientos`. El catálogo de hardware se crea de manera independiente.
5.  **Consulta de Responsabilidad**: Cuando el frontend pide el listado, la API infiere dinámicamente que al no contar con movimientos en el historial, su responsable actual es `"N/A (Custodia)"` (o `"Sin movimientos"` si es la primera vez).

```mermaid
sequenceDiagram
    participant Web as registros.html
    participant API as FastAPI (main.py)
    participant DB as SQL Server (TI_AES)
    
    Web->>API: POST /equipos (16 campos de hardware)
    API->>DB: Consultar unicidad de serie / código
    alt Serie o Código ya existen
        DB-->>API: Registro duplicado
        API-->>Web: HTTP 400 (Serie/Código duplicado)
    else Datos únicos y válidos
        API->>DB: INSERT INTO equipos
        DB-->>API: Confirmación (ID generado)
        API-->>Web: HTTP 201 (Equipo creado con éxito)
    end
```

---

### Camino B: Movimientos Express y Trazabilidad (Modal)
Cuando se reasigna la ubicación, licencias o custodia de un dispositivo, se utiliza el formulario integrado en el modal de historial:

1.  **Apertura del Modal**: Al abrir el modal de trazabilidad desde `index.html`, se carga el historial de movimientos consultando `GET /equipos/{id}`. El backend devuelve los detalles del equipo adjuntando toda la lista de filas de la tabla `movimientos` ordenadas cronológicamente.
2.  **Selección del Tipo de Movimiento**:
    *   **"En Stock"** o **"Devuelto"**: El frontend selecciona automáticamente a `SOPORTE TI AES` como responsable y deshabilita la edición de este campo.
    *   **"Entregado"**: El usuario selecciona un colaborador de la lista desplegable cargada en tiempo real.
3.  **Envío de Datos**: Al presionar "Procesar Movimiento", el cliente envía un `POST /movimientos` al backend.
4.  **Procesamiento Atómico en el Backend**:
    *   Si es `"En Stock"` o `"Devuelto"`, el backend asigna el `usuario_id` del movimiento al ID correspondiente de la cuenta `SOPORTE_TI_AES`.
    *   Si es `"Entregado"`, valida que el colaborador exista y toma su ID real.
    *   **Actualización de Catálogo**: Dentro de la misma transacción, actualiza el `estado` (con el tipo de movimiento) y la `ubicacion` física actual de la fila del dispositivo en la tabla `equipos`.
    *   **Inserción de Auditoría**: Inserta una nueva fila de auditoría en la tabla `movimientos` con marcas de tiempo (`TIMESTAMP` automático), licencias, antivirus y comentarios.
5.  **Actualización Reactiva del Cliente**: Al recibir respuesta satisfactoria `201 Created`, el modal recarga su línea de tiempo mostrando la nueva transacción arriba del todo, y actualiza de fondo la tabla principal de catálogo, sin cerrar el modal ni refrescar la página.

```mermaid
sequenceDiagram
    participant Modal as Formulario Modal (index.html)
    participant API as FastAPI (main.py)
    participant DB as SQL Server (TI_AES)
    
    Modal->>API: POST /movimientos (equipo_id, usuario_id, tipo_mov, ubicacion, licencias, comentarios)
    API->>DB: Buscar equipo en DB
    alt Equipo no existe
        API-->>Modal: HTTP 404 (No encontrado)
    else Equipo confirmado
        alt Tipo = "En Stock" / "Devuelto"
            API->>API: Asignar usuario_id = ID Custodio (SOPORTE_TI_AES)
        end
        API->>DB: UPDATE equipos SET estado = tipo_mov, ubicacion = nueva_ubicacion
        API->>DB: INSERT INTO movimientos (historial de auditoría)
        DB-->>API: Confirmación de Transacción
        API-->>Modal: HTTP 201 (Movimiento Guardado)
        Note over Modal: Recarga línea de tiempo y tabla principal
    end
```

---

## 2. Estructura de Vistas (Frontend)

El frontend se divide en dos vistas HTML premium e independientes para optimizar la ergonomía de pantalla completa de cada proceso:

```
[Cliente Web (Navegador)]
      │
      ├─► GET / (Carga index.html) ────► Panel de Operaciones, Trazabilidad y Borrado de Equipos
      │
      └─► GET /registros ──────────────► Altas de Personal (Apartado 1) y Catálogo de Hardware (Apartado 2)
```

### 1. `index.html` (Vista de Operaciones y Movimientos)
*   **Propósito**: Actuar como el panel principal de control diario de TI.
*   **Componentes Visuales**:
    *   Estadísticas de control superior (Contadores de equipos en stock, entregados y devueltos).
    *   Tabla a pantalla completa del catálogo técnico (`cod_interno`, `serie`, marca/modelo, responsable actual, ubicación actual y estado con badges de colores).
    *   Buscador global interactivo y selector de filtros de estado.
    *   Modal dinámico de Historial: Contiene la línea de tiempo de auditoría y, en su parte inferior, el formulario para realizar reasignaciones express en el acto.
*   **Comunicación con API**:
    *   `GET /equipos`: Carga y filtra los equipos del catálogo.
    *   `GET /equipos/{id}`: Trae el detalle del equipo y sus movimientos para el modal.
    *   `GET /usuarios`: Carga la lista de colaboradores para el dropdown de reasignaciones del modal.
    *   `POST /movimientos`: Registra un nuevo movimiento de TI desde el modal.
    *   `DELETE /equipos/{id}`: Elimina un equipo si no tiene historial activo.

### 2. `registros.html` (Vista de Altas)
*   **Propósito**: Centralizar y aislar la carga inicial de datos del catálogo y personal.
*   **Componentes Visuales**:
    *   **Formulario de Registro de Personal**: Con validador de DNI en tiempo real (consultando a la API con debounce de tecleo para detectar si es un DNI nuevo o ya registrado).
    *   **Formulario de Alta de Hardware**: Formulario técnico de 16 campos.
    *   **Lista de Colaboradores**: Muestra a la izquierda la lista de usuarios creados en SQL Server con botón de eliminación.
*   **Comunicación con API**:
    *   `GET /usuarios/dni/{dni}`: Validador en tiempo real de DNI.
    *   `POST /usuarios`: Guarda colaboradores nuevos o actualiza los datos de existentes.
    *   `POST /equipos`: Registra equipos de forma pura en el catálogo de hardware.
    *   `GET /usuarios`: Muestra la lista de personal en tiempo real.
    *   `DELETE /usuarios/{id}`: Borra colaboradores si no tienen equipos bajo su custodia.

---

## 3. Endpoints Activos de la API (`main.py`)

La API de FastAPI expone los siguientes endpoints RESTful integrados con SQLAlchemy sobre la base de datos `TI_AES`:

### Páginas Web (FileResponse)
*   `GET /`: Sirve el archivo `index.html` (Panel de Control).
*   `GET /registros`: Sirve el archivo `registros.html` (Vistas de Alta).

### Personal / Usuarios
*   `POST /usuarios`: Registra un colaborador nuevo o actualiza sus campos si no hay conflictos.
*   `GET /usuarios`: Devuelve la lista completa de colaboradores con sus ID.
*   `GET /usuarios/dni/{dni}`: Busca y devuelve un colaborador específico por su número de DNI.
*   `DELETE /usuarios/{id_usuario}`: Elimina un colaborador si no está asociado a movimientos. Bloquea la eliminación del usuario con DNI `SOPORTE_TI_AES`.

### Equipos / Hardware
*   `POST /equipos`: Crea un equipo puro en catálogo. Valida unicidad de código y serie.
*   `GET /equipos`: Devuelve todos los equipos registrados, asociándoles dinámicamente su responsable actual.
*   `GET /equipos/{id}`: Devuelve la ficha técnica de un equipo incluyendo todo su historial de movimientos.
*   `GET /equipos/buscar/{query}`: Permite buscar y validar la existencia de un equipo por su código interno o número de serie.
*   `DELETE /equipos/{id}`: Elimina una fila de hardware del catálogo. Si SQL Server retorna un error de integridad referencial (por FK en movimientos), se intercepta la excepción para evitar caídas y devolver una alerta en pantalla.

### Historial de Movimientos
*   `POST /movimientos`: Registra un movimiento express, actualiza el estado y la ubicación física en el equipo correspondiente, y guarda el registro de auditoría de forma atómica.

import json
import urllib.request
import urllib.error
import random

BASE_URL = "http://127.0.0.1:8000"

def make_request(path, method="GET", data=None):
    url = f"{BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    req_data = json.dumps(data).encode("utf-8") if data else None
    
    req = urllib.request.Request(url, data=req_data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            res_data = response.read().decode("utf-8")
            return response.status, json.loads(res_data) if res_data else None
    except urllib.error.HTTPError as e:
        error_msg = e.read().decode("utf-8")
        try:
            return e.code, json.loads(error_msg)
        except:
            return e.code, error_msg

def run_tests():
    print("=== Iniciando Pruebas de Gestión de Estados de Hardware y Bajas ===")
    
    # 0. Pruebas de Gestión de Áreas
    print("\n0. Probando endpoints de áreas...")
    
    # 0.1 Registrar área
    test_area_name = f"Area Test {random.randint(100, 999)}"
    print(f"  - Creando área '{test_area_name}'...")
    status, response = make_request("/areas", "POST", {"nombre": test_area_name})
    print(f"    Status esperado (201): Recibido {status}")
    if status == 201:
        test_area_id = response.get("id")
        print(f"    Área registrada con ID {test_area_id}")
    else:
        print(f"ERROR al registrar área: {response}")
        return

    # 0.2 Listar áreas
    print("  - Listando áreas creadas (GET /areas)...")
    status, response = make_request("/areas")
    print(f"    Status esperado (200): Recibido {status}")
    if status == 200:
        names = [a.get("nombre") for a in response]
        print(f"    Áreas encontradas: {names}")
        if test_area_name in names and "Almacén TI" in names:
            print("    ÉXITO: Áreas encontradas correctamente.")
        else:
            print("    ERROR: Alguna área no se listó.")
            return
    else:
        print(f"ERROR al listar áreas: {response}")
        return

    # 0.3 Intentar borrar "Almacén TI" (debe fallar)
    print("  - Intentando eliminar el área fija 'Almacén TI' (debe fallar)...")
    almacen_ti_obj = next((a for a in response if a.get("nombre") == "Almacén TI"), None)
    if almacen_ti_obj:
        status_err, response_err = make_request(f"/areas/{almacen_ti_obj.get('id')}", "DELETE")
        print(f"    Status esperado (400): Recibido {status_err}")
        if status_err == 400:
            print("    ÉXITO: El sistema bloqueó la eliminación de 'Almacén TI'.")
        else:
            print(f"    ERROR: Se permitió eliminar el área fija o retornó otro error: {status_err}")
            return

    # 0.4 Eliminar área creada
    print(f"  - Eliminando área de pruebas ID {test_area_id}...")
    status, response = make_request(f"/areas/{test_area_id}", "DELETE")
    print(f"    Status esperado (204): Recibido {status}")
    # Nota: la petición exitosa con HTTP_204 devuelve response = None
    if status == 204 or status == 200:
        print("    ÉXITO: Área de pruebas eliminada correctamente.")
    else:
        print(f"    ERROR al eliminar área de pruebas: {response}")
        return

    test_dni = str(random.randint(10000000, 99999999))
    test_serie = f"SN-EST-{random.randint(1000, 9999)}"
    test_cod = f"COD-EST-{random.randint(1000, 9999)}"

    # 1. Registrar Colaborador de Pruebas
    print(f"\n1. Registrando colaborador con DNI {test_dni} (POST /usuarios)...")
    colab_data = {
        "dni": test_dni,
        "responsable": "Maria Colaboradora",
        "area": "Recursos Humanos"
    }
    status, response = make_request("/usuarios", "POST", colab_data)
    print(f"Status esperado (201): Recibido {status}")
    if status == 201:
        colab_id = response.get("id_usuario")
        print(f"Colaborador registrado: ID {colab_id} | Responsable: {response.get('responsable')}")
    else:
        print(f"ERROR: {response}")
        return

    # 2. Editar Colaborador de Pruebas
    print(f"\n2. Modificando colaborador ID {colab_id} (PUT /usuarios/{colab_id})...")
    edit_colab_data = {
        "responsable": "Maria Editada",
        "area": "Talento Humano"
    }
    status, response = make_request(f"/usuarios/{colab_id}", "PUT", edit_colab_data)
    print(f"Status esperado (200): Recibido {status}")
    if status == 200:
        print(f"Colaborador actualizado: Responsable: '{response.get('responsable')}' | Área: '{response.get('area')}'")
        if response.get("responsable") == "Maria Editada" and response.get("area") == "Talento Humano":
            print("ÉXITO: Edición de colaborador validada.")
        else:
            print("ERROR: Algún campo de colaborador no se actualizó.")
            return
    else:
        print(f"ERROR: {response}")
        return

    # 3. Alta de Hardware Limpia (sin enviar estados)
    print(f"\n3. Registrando hardware limpio sin enviar estado ni estado_fisico (POST /equipos)...")
    equip_data = {
        "cod_interno": test_cod,
        "empresa_compra": "AES PERU S.A.",
        "equipo": "Laptop Ingenieria",
        "linea": "Corporativa",
        "marca": "Lenovo",
        "modelo": "ThinkPad T14",
        "serie": test_serie,
        "det_procesador": "AMD Ryzen 7",
        "ram": "16GB DDR4",
        "disco": "512GB SSD",
        "serie_cargador": "CHG-LEN-65W",
        "fecha_compra": "2026-07-10",
        "tipo": "Laptop",
        "ubicacion": "Almacén Principal"
    }
    status, response = make_request("/equipos", "POST", equip_data)
    print(f"Status esperado (201): Recibido {status}")
    if status == 201:
        equipo_id = response.get("id")
        print("Hardware registrado con éxito:")
        print(f" - ID: {equipo_id}")
        print(f" - Estado Operativo (esperado 'En Stock'): '{response.get('estado')}'")
        print(f" - Estado Físico (esperado 'Operativo'): '{response.get('estado_fisico')}'")
        print(f" - Ubicación (esperado 'Almacén Principal'): '{response.get('ubicacion')}'")
        
        if (response.get("estado") == "En Stock" and 
            response.get("estado_fisico") == "Operativo" and 
            response.get("ubicacion") == "Almacén Principal"):
            print("ÉXITO: Valores por defecto obligatorios aplicados correctamente.")
        else:
            print("ERROR: Fallo al asignar los valores obligatorios en el alta pura.")
            return
    else:
        print(f"ERROR: {response}")
        return

    # 4. Modificar Estado Físico a 'Inoperativo' (Baja Automática)
    print(f"\n4. Cambiando estado_fisico a 'Inoperativo' (PUT /equipos/{equipo_id})...")
    edit_equip_data = {
        "estado_fisico": "Inoperativo"
    }
    status, response = make_request(f"/equipos/{equipo_id}", "PUT", edit_equip_data)
    print(f"Status esperado (200): Recibido {status}")
    if status == 200:
        print(f" - Estado Físico: '{response.get('estado_fisico')}'")
        print(f" - Estado Operativo (esperado 'Baja'): '{response.get('estado')}'")
        if response.get("estado_fisico") == "Inoperativo" and response.get("estado") == "Baja":
            print("ÉXITO: Propagación automática de baja confirmada.")
        else:
            print("ERROR: El estado operativo no cambió a 'Baja'.")
            return
    else:
        print(f"ERROR: {response}")
        return

    # 5. Modificar Estado Físico a 'Operativo' nuevamente (Reactivación)
    print(f"\n5. Restaurando estado_fisico a 'Operativo' (PUT /equipos/{equipo_id})...")
    reactivate_equip_data = {
        "estado_fisico": "Operativo"
    }
    status, response = make_request(f"/equipos/{equipo_id}", "PUT", reactivate_equip_data)
    print(f"Status esperado (200): Recibido {status}")
    if status == 200:
        print(f" - Estado Físico: '{response.get('estado_fisico')}'")
        print(f" - Estado Operativo (esperado 'En Stock'): '{response.get('estado')}'")
        if response.get("estado_fisico") == "Operativo" and response.get("estado") == "En Stock":
            print("ÉXITO: Equipo reactivado correctamente a 'En Stock'.")
        else:
            print("ERROR: El equipo no retornó al estado 'En Stock'.")
            return
    else:
        print(f"ERROR: {response}")
        return

    # 6. Validar consistencia transaccional (Evitar doble entrega consecutiva)
    print(f"\n6. Probando consistencia transaccional (Doble entrega consecutiva)...")
    
    # 6.1 Registrar primer entrega
    print(f"  - Registrando primer entrega para el equipo ID {equipo_id} a colaborador ID {colab_id}...")
    mov_data_1 = {
        "equipo_id": equipo_id,
        "usuario_id": colab_id,
        "tipo_movimiento": "Entregado",
        "ubicacion": "Talento Humano",
        "cargador": True,
        "mochila": True,
        "mouse": True,
        "estado_estetico": "Excelente"
    }
    status, response = make_request("/movimientos", "POST", mov_data_1)
    print(f"    Status esperado (201): Recibido {status}")
    if status != 201:
        print(f"    ERROR al registrar primera entrega: {response}")
        return

    # 6.2 Intentar registrar segunda entrega consecutiva (debe fallar)
    print(f"  - Registrando segunda entrega consecutiva (debe fallar)...")
    mov_data_2 = {
        "equipo_id": equipo_id,
        "usuario_id": colab_id,
        "tipo_movimiento": "Entregado",
        "ubicacion": "Talento Humano",
        "cargador": True,
        "mochila": True,
        "mouse": True,
        "estado_estetico": "Excelente"
    }
    status_err, response_err = make_request("/movimientos", "POST", mov_data_2)
    print(f"    Status esperado (400): Recibido {status_err}")
    if status_err == 400:
        detail_msg = response_err.get("detail")
        print(f"    Detalle del error (esperado 'El activo ya se encuentra entregado...'): '{detail_msg}'")
        if detail_msg == "El activo ya se encuentra entregado. Debe registrar una devolución primero":
            print("    ÉXITO: Consistencia transaccional validada correctamente en el backend.")
        else:
            print("    ERROR: Mensaje de error incorrecto.")
            return
    else:
        print(f"    ERROR: Se permitió registrar doble entrega o retornó otro error: {status_err}")
        return

    print("\n=== TODAS LAS PRUEBAS DE LA NUEVA RESTRUCTURACIÓN LOGRARON ÉXITO TOTAL ===")

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"Error de conexión con el backend local: {e}")

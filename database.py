import os
import pyodbc
import pymssql
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Cargar variables del archivo .env
load_dotenv()

# Configuración de credenciales y servidor
SQL_PASSWORD = os.getenv("SQL_PASSWORD", "PonAquiTuClaveDeSA")
SQL_USER = "sa"
SQL_SERVER = r"LP-LYARASCA-AES\SQL2025"
SQL_DATABASE = "TI_AES"

# Detectar drivers ODBC instalados en el sistema Windows
available_drivers = pyodbc.drivers()
print(f"--- Drivers ODBC detectados en el sistema: {available_drivers} ---")

# Lista de drivers compatibles en orden de preferencia
drivers_to_try = [
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "SQL Server Native Client 11.0",
    "SQL Server"
]

selected_driver = None
for driver in drivers_to_try:
    if driver in available_drivers:
        selected_driver = driver
        break

if selected_driver:
    print(f"--- Configurando conexión usando pyodbc con el driver: '{selected_driver}' ---")
    
    # Usamos una función creadora nativa para evitar que SQLAlchemy o URL-escape
    # alteren el nombre del host o contraseña
    def get_connection():
        conn_str = (
            f"DRIVER={{{selected_driver}}};"
            f"SERVER={SQL_SERVER};"
            f"DATABASE={SQL_DATABASE};"
            f"UID={SQL_USER};"
            f"PWD={SQL_PASSWORD};"
            f"TrustServerCertificate=yes;"
            f"Encrypt=optional;"
        )
        return pyodbc.connect(conn_str)
        
    engine = create_engine("mssql+pyodbc://", creator=get_connection)
else:
    print("--- No se encontraron drivers ODBC. Usando pymssql como fallback (Requiere TCP/IP activo) ---")
    
    def get_connection():
        return pymssql.connect(
            server=SQL_SERVER,
            user=SQL_USER,
            password=SQL_PASSWORD,
            database=SQL_DATABASE
        )
        
    engine = create_engine("mssql+pymssql://", creator=get_connection)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependencia para obtener la sesión de base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

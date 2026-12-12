import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from app.core import arranque_seguro
from app.core.config import configuracion
from app.core.database import SesionLocal, engine, Base, es_modo_local
from app.core.migracion_autores import actualizar_esquema_materiales
from app.core.migracion_multa_monto import agregar_monto_pagado
from app.core.migracion_retiro import agregar_fecha_retiro_solicitada
from app.rutas import (
    auth,
    ajustes_sistema,
    autores,
    bitacora,
    categorias,
    dashboard,
    devoluciones,
    editoriales,
    local,
    multas,
    materiales,
    prestamos,
    reportes,
    respaldo,
    solicitudes,
    sync,
    usuarios,
)

# Los registros INFO de la aplicacion (por ejemplo, correos enviados) deben verse en los
# logs del servidor; por defecto Python solo muestra los de nivel WARNING.
logging.getLogger("app").setLevel(logging.INFO)
if not logging.getLogger().handlers:
    logging.basicConfig(format="%(levelname)s:     %(name)s - %(message)s")

# En produccion no se arranca con la clave de sesion de ejemplo.
arranque_seguro.verificar(configuracion)

# Crear tablas en la base de datos
Base.metadata.create_all(bind=engine)
# Pone al dia una base creada antes de los autores y las cantidades (repetible; no hace nada
# si ya esta al dia). Tambien lo hace la migracion de Alembic en el servidor.
with engine.begin() as _conexion:
    actualizar_esquema_materiales(_conexion)
    agregar_fecha_retiro_solicitada(_conexion)
    agregar_monto_pagado(_conexion)


@asynccontextmanager
async def ciclo_de_vida(_app: FastAPI):
    """En el ejecutable de escritorio, sincroniza solo mientras el programa esta abierto."""
    detener = None
    if es_modo_local():
        from app.sync.bucle import iniciar_bucle
        from app.sync.instancia import motor

        detener = iniciar_bucle(motor, SesionLocal)
    yield
    if detener is not None:
        detener.set()


app = FastAPI(
    title="BiblioGest API",
    description="API REST para el Sistema Multiplataforma de Gestion Bibliotecaria BiblioGest",
    version=configuracion.VERSION,
    lifespan=ciclo_de_vida,
)

# Configuracion CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=arranque_seguro.origenes_permitidos(configuracion),
    allow_origin_regex=arranque_seguro.regex_de_origenes(configuracion),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Las listas grandes (cientos de KB de JSON) se comprimen: en el servidor gratuito la red es lo lento.
app.add_middleware(GZipMiddleware, minimum_size=1024)

# Registrar rutas
app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(materiales.router)
app.include_router(categorias.router)
app.include_router(autores.router)
app.include_router(solicitudes.router)
app.include_router(prestamos.router)
app.include_router(devoluciones.router)
app.include_router(multas.router)
app.include_router(ajustes_sistema.router)
app.include_router(bitacora.router)
app.include_router(dashboard.router)
app.include_router(reportes.router)
app.include_router(editoriales.router)
app.include_router(respaldo.router)
app.include_router(sync.router)

# Solo el ejecutable de escritorio tiene configuracion y sincronizacion propias.
if es_modo_local():
    app.include_router(local.router)


@app.get("/", tags=["Salud"])
async def root():
    return {
        "estado": "online",
        "sistema": "BiblioGest API",
        "version": configuracion.VERSION,
        "modo": "local" if es_modo_local() else "central",
    }


@app.get("/health", tags=["Salud"])
async def health_check():
    return {"estado": "ok"}

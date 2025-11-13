"""
Aplicación principal FastAPI - AI Bakery Optimizer
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import time
from contextlib import asynccontextmanager

from app.core.config import settings
from app.models.database import init_db

# Importar routers (los crearemos después)
# from app.api.v1 import auth, bakeries, products, predictions, alerts, reports

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Maneja el ciclo de vida de la aplicación"""
    # Startup
    print("🚀 Iniciando AI Bakery Optimizer...")
    print(f"📊 Entorno: {settings.ENVIRONMENT}")
    print(f"🔐 Debug: {settings.DEBUG}")

    # Inicializar base de datos
    try:
        init_db()
        print("✅ Base de datos inicializada")
    except Exception as e:
        print(f"❌ Error inicializando base de datos: {e}")

    yield

    # Shutdown
    print("👋 Cerrando AI Bakery Optimizer...")


# Crear aplicación
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API para optimización de inventarios en panaderías con IA",
    docs_url=settings.API_DOCS_URL if settings.API_DOCS_ENABLED else None,
    redoc_url=settings.API_REDOC_URL if settings.API_DOCS_ENABLED else None,
    lifespan=lifespan
)

# Configurar Rate Limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware de compresión
app.add_middleware(GZipMiddleware, minimum_size=1000)


# Middleware para logging y timing
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Agrega tiempo de procesamiento en headers"""
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response


# Exception handlers
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Maneja errores de validación"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
            "message": "Error de validación en los datos enviados"
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Maneja excepciones globales"""
    if settings.DEBUG:
        raise exc

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "message": "Error interno del servidor",
            "detail": str(exc) if settings.DEBUG else "Contacte al administrador"
        },
    )


# Rutas principales
@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz"""
    return {
        "message": "🥖 AI Bakery Optimizer API",
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": settings.API_DOCS_URL if settings.API_DOCS_ENABLED else None,
        "environment": settings.ENVIRONMENT
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.time(),
        "environment": settings.ENVIRONMENT
    }


@app.get("/api/v1/info", tags=["Info"])
async def api_info():
    """Información de la API"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "description": "API para optimización de inventarios con IA",
        "features": [
            "Predicción de demanda (ARIMA, LSTM, Regresión)",
            "Integración con clima y eventos",
            "Soporte IoT (MQTT)",
            "Alertas inteligentes",
            "Reportes exportables (PDF/Excel)",
            "Multi-panadería",
            "Dashboard en tiempo real"
        ],
        "endpoints": {
            "auth": "/api/v1/auth",
            "bakeries": "/api/v1/bakeries",
            "products": "/api/v1/products",
            "sales": "/api/v1/sales",
            "predictions": "/api/v1/predictions",
            "alerts": "/api/v1/alerts",
            "reports": "/api/v1/reports",
            "external": "/api/v1/external"
        }
    }


# Incluir routers (cuando los creemos)
# app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
# app.include_router(bakeries.router, prefix="/api/v1/bakeries", tags=["Bakeries"])
# app.include_router(products.router, prefix="/api/v1/products", tags=["Products"])
# app.include_router(predictions.router, prefix="/api/v1/predictions", tags=["Predictions"])
# app.include_router(alerts.router, prefix="/api/v1/alerts", tags=["Alerts"])
# app.include_router(reports.router, prefix="/api/v1/reports", tags=["Reports"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )

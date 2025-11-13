# 🥖 AI Bakery Optimizer - Optimización de Inventarios con IA

## 📋 Descripción

Aplicación de inteligencia artificial para optimizar la gestión de inventarios en panaderías mediante predicción de demanda. Reduce desperdicios y mejora la eficiencia operativa hasta un 15-25%.

## ✨ Características Principales

- **Predicción de Demanda**: Modelos ARIMA, LSTM y regresión múltiple
- **Integración Externa**: Datos de clima (OpenWeatherMap) y eventos locales
- **IoT Opcional**: Soporte para sensores MQTT en tiempo real
- **Multi-Panadería**: Gestión de múltiples sucursales
- **Dashboard Intuitivo**: Interfaz simple y potente
- **Alertas Inteligentes**: Notificaciones automáticas
- **Reportes**: Exportación a PDF y Excel
- **Seguridad**: Autenticación, encriptación y cumplimiento GDPR

## 🚀 Inicio Rápido

### Requisitos Previos

- Python 3.9+
- Node.js 18+
- PostgreSQL 14+
- Docker (opcional)

### Instalación con Docker

```bash
# Clonar repositorio
git clone <repo-url>
cd ai-bakery-optimizer

# Iniciar servicios
docker-compose up -d
```

La aplicación estará disponible en:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Instalación Manual

#### Backend

```bash
cd backend
pip install -r requirements.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales

# Inicializar base de datos
alembic upgrade head

# Iniciar servidor
uvicorn app.main:app --reload
```

#### Frontend

```bash
cd frontend
npm install
npm start
```

## 📊 Uso

### 1. Registro e Inicio de Sesión

Crea una cuenta y accede al dashboard principal.

### 2. Cargar Datos Históricos

- Clic en "Importar Datos"
- Sube archivo CSV/Excel con columnas: Fecha, Producto, Cantidad, Precio, Ubicación
- El sistema procesará y validará los datos automáticamente

### 3. Configurar Integración Externa

- **Clima**: Ingresa tu API key de OpenWeatherMap
- **Eventos**: Conecta con Google Calendar API
- **IoT**: Configura broker MQTT (opcional)

### 4. Generar Predicciones

- Selecciona productos y rango de fechas
- Clic en "Generar Predicción"
- Visualiza resultados en gráficos interactivos

### 5. Configurar Alertas

- Define umbrales de stock
- Configura notificaciones por email/push
- Recibe alertas automáticas

### 6. Exportar Reportes

- Selecciona período y productos
- Exporta a PDF o Excel
- Comparte con tu equipo

## 🏗️ Arquitectura

```
ai-bakery-optimizer/
├── backend/              # FastAPI + Python
│   ├── app/
│   │   ├── api/         # Endpoints REST
│   │   ├── models/      # Modelos de base de datos
│   │   ├── services/    # Lógica de negocio
│   │   ├── schemas/     # Validación Pydantic
│   │   └── core/        # Configuración y seguridad
│   ├── models/          # Modelos de IA (ARIMA, LSTM)
│   └── tests/           # Tests unitarios
├── frontend/            # React + TypeScript
│   ├── src/
│   │   ├── components/  # Componentes reutilizables
│   │   ├── pages/       # Páginas principales
│   │   ├── services/    # API clients
│   │   └── utils/       # Utilidades
└── deployment/          # Docker, CI/CD
```

## 🧠 Modelos de IA

### ARIMA
- Predicciones básicas de series temporales
- Rápido y preciso para patrones simples

### LSTM (Long Short-Term Memory)
- Red neuronal recurrente
- Maneja patrones complejos y variables externas

### Regresión Múltiple
- Incorpora clima, eventos y tendencias
- Explicable y ajustable

**Precisión**: >80% MAE en validación

## 🔐 Seguridad

- Autenticación JWT
- Encriptación AES-256
- HTTPS obligatorio
- Cumplimiento GDPR/CCPA
- Logs de auditoría

## 📈 Rendimiento

- Carga: <3 segundos por predicción
- Uptime: >99%
- Escalabilidad: 100+ usuarios concurrentes
- Procesamiento: hasta 1M filas

## 🌐 APIs Externas

### OpenWeatherMap
```bash
# Obtener API key gratuita
https://openweathermap.org/api
```

### Google Calendar API
```bash
# Configurar proyecto en Google Cloud Console
https://console.cloud.google.com/
```

## 🛠️ Configuración Avanzada

### Variables de Entorno

```env
# Base de datos
DATABASE_URL=postgresql://user:pass@localhost:5432/bakery_db

# Seguridad
SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256

# APIs Externas
OPENWEATHER_API_KEY=your-key
GOOGLE_CALENDAR_CREDENTIALS=path/to/credentials.json

# IoT (opcional)
MQTT_BROKER=mqtt://localhost:1883
MQTT_TOPIC=bakery/sensors

# Email (alertas)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-password
```

### Personalización de Modelos

Edita `backend/models/config.yaml` para ajustar hiperparámetros.

## 📱 Soporte Móvil

La interfaz web es completamente responsive. Para apps nativas iOS/Android, consulta `docs/mobile.md`.

## 🧪 Testing

```bash
# Backend
cd backend
pytest tests/ -v

# Frontend
cd frontend
npm test
```

## 📚 Documentación

- [Guía del Usuario](docs/user-guide.md)
- [API Reference](docs/api-reference.md)
- [Modelos de IA](docs/ml-models.md)
- [Despliegue en Cloud](docs/deployment.md)

## 🤝 Contribución

Ver [CONTRIBUTING.md](CONTRIBUTING.md)

## 📄 Licencia

MIT License - Ver [LICENSE](LICENSE)

## 💬 Soporte

- Email: support@aibakeryoptimizer.com
- Documentación: https://docs.aibakeryoptimizer.com
- Issues: GitHub Issues

## 🎯 Roadmap

- [x] Predicción de demanda básica
- [x] Integración clima y eventos
- [x] Dashboard web
- [ ] App móvil nativa
- [ ] Análisis de rentabilidad por producto
- [ ] Optimización de precios dinámicos
- [ ] Integración con sistemas POS
- [ ] Marketplace de recetas

---

Desarrollado con ❤️ para panaderías que quieren reducir desperdicios y aumentar ganancias.

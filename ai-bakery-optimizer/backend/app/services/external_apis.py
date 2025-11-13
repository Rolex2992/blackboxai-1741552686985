"""
Servicio para integración con APIs externas (Clima, Eventos)
"""
import requests
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import asyncio
import aiohttp
from pyowm import OWM
from pyowm.utils.config import get_default_config
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import pickle
import os

from app.core.config import settings


class WeatherService:
    """Servicio para obtener datos climáticos de OpenWeatherMap"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializa el servicio de clima

        Args:
            api_key: API key de OpenWeatherMap (usa configuración global si no se provee)
        """
        self.api_key = api_key or settings.OPENWEATHER_API_KEY
        if self.api_key:
            config_dict = get_default_config()
            config_dict['language'] = 'es'
            self.owm = OWM(self.api_key, config_dict)
            self.weather_manager = self.owm.weather_manager()

    async def get_current_weather(self, city: str, country: str = "MX") -> Dict:
        """
        Obtiene clima actual para una ciudad

        Args:
            city: Nombre de la ciudad
            country: Código de país (por defecto México)

        Returns:
            Diccionario con datos climáticos
        """
        if not self.api_key:
            return {"error": "API key no configurada"}

        try:
            observation = self.weather_manager.weather_at_place(f"{city},{country}")
            weather = observation.weather

            return {
                "temperature": weather.temperature('celsius')['temp'],
                "feels_like": weather.temperature('celsius')['feels_like'],
                "humidity": weather.humidity,
                "pressure": weather.pressure['press'],
                "condition": weather.detailed_status,
                "wind_speed": weather.wind()['speed'],
                "rain": weather.rain.get('1h', 0) if weather.rain else 0,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {"error": f"Error obteniendo clima: {str(e)}"}

    async def get_weather_forecast(
        self,
        city: str,
        days: int = 7,
        country: str = "MX"
    ) -> List[Dict]:
        """
        Obtiene pronóstico del clima para varios días

        Args:
            city: Nombre de la ciudad
            days: Días de pronóstico (máximo 5 días gratis)
            country: Código de país

        Returns:
            Lista de diccionarios con pronóstico diario
        """
        if not self.api_key:
            return [{"error": "API key no configurada"}]

        try:
            # OpenWeatherMap API gratuita: 5 días, 3 horas
            forecast = self.weather_manager.forecast_at_place(f"{city},{country}", '3h')

            daily_forecasts = []
            current_date = None

            for weather in forecast.forecast.weathers[:days*8]:  # 8 intervalos por día
                weather_date = datetime.fromtimestamp(weather.reference_time())

                if current_date != weather_date.date():
                    current_date = weather_date.date()

                    daily_forecasts.append({
                        "date": current_date.isoformat(),
                        "temperature": weather.temperature('celsius')['temp'],
                        "feels_like": weather.temperature('celsius')['feels_like'],
                        "humidity": weather.humidity,
                        "precipitation": weather.rain.get('3h', 0) if weather.rain else 0,
                        "condition": weather.detailed_status,
                        "wind_speed": weather.wind()['speed']
                    })

            return daily_forecasts

        except Exception as e:
            return [{"error": f"Error obteniendo pronóstico: {str(e)}"}]

    async def get_weather_by_coordinates(
        self,
        latitude: float,
        longitude: float
    ) -> Dict:
        """
        Obtiene clima por coordenadas geográficas

        Args:
            latitude: Latitud
            longitude: Longitud

        Returns:
            Diccionario con datos climáticos
        """
        if not self.api_key:
            return {"error": "API key no configurada"}

        try:
            observation = self.weather_manager.weather_at_coords(latitude, longitude)
            weather = observation.weather

            return {
                "temperature": weather.temperature('celsius')['temp'],
                "feels_like": weather.temperature('celsius')['feels_like'],
                "humidity": weather.humidity,
                "precipitation": weather.rain.get('1h', 0) if weather.rain else 0,
                "condition": weather.detailed_status,
                "timestamp": datetime.now().isoformat()
            }
        except Exception as e:
            return {"error": f"Error obteniendo clima: {str(e)}"}


class CalendarService:
    """Servicio para obtener eventos de Google Calendar"""

    SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']

    def __init__(self, credentials_path: Optional[str] = None):
        """
        Inicializa el servicio de calendario

        Args:
            credentials_path: Ruta al archivo de credenciales JSON
        """
        self.credentials_path = credentials_path or settings.GOOGLE_CALENDAR_CREDENTIALS_PATH
        self.token_path = settings.GOOGLE_CALENDAR_TOKEN_PATH
        self.service = None

    def authenticate(self):
        """Autentica con Google Calendar API"""
        creds = None

        # Token guardado de sesión anterior
        if os.path.exists(self.token_path):
            with open(self.token_path, 'rb') as token:
                creds = pickle.load(token)

        # Si no hay credenciales válidas, solicitar login
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_path):
                    raise FileNotFoundError(
                        "Archivo de credenciales no encontrado. "
                        "Descarga desde Google Cloud Console."
                    )

                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, self.SCOPES
                )
                creds = flow.run_local_server(port=0)

            # Guardar credenciales para próxima ejecución
            with open(self.token_path, 'wb') as token:
                pickle.dump(creds, token)

        self.service = build('calendar', 'v3', credentials=creds)

    async def get_events(
        self,
        start_date: datetime,
        end_date: datetime,
        calendar_id: str = 'primary'
    ) -> List[Dict]:
        """
        Obtiene eventos del calendario en un rango de fechas

        Args:
            start_date: Fecha de inicio
            end_date: Fecha de fin
            calendar_id: ID del calendario ('primary' por defecto)

        Returns:
            Lista de eventos
        """
        if not self.service:
            try:
                self.authenticate()
            except Exception as e:
                return [{"error": f"Error autenticando: {str(e)}"}]

        try:
            events_result = self.service.events().list(
                calendarId=calendar_id,
                timeMin=start_date.isoformat() + 'Z',
                timeMax=end_date.isoformat() + 'Z',
                singleEvents=True,
                orderBy='startTime'
            ).execute()

            events = events_result.get('items', [])

            formatted_events = []
            for event in events:
                formatted_events.append({
                    "name": event.get('summary', 'Sin título'),
                    "description": event.get('description', ''),
                    "start": event['start'].get('dateTime', event['start'].get('date')),
                    "end": event['end'].get('dateTime', event['end'].get('date')),
                    "location": event.get('location', '')
                })

            return formatted_events

        except Exception as e:
            return [{"error": f"Error obteniendo eventos: {str(e)}"}]

    async def get_holidays(
        self,
        year: int,
        country: str = "es.mexican#holiday@group.v.calendar.google.com"
    ) -> List[Dict]:
        """
        Obtiene días festivos del calendario de Google

        Args:
            year: Año para buscar festivos
            country: ID del calendario de festivos

        Returns:
            Lista de festivos
        """
        start_date = datetime(year, 1, 1)
        end_date = datetime(year, 12, 31)

        return await self.get_events(start_date, end_date, country)


class LocalEventsService:
    """Servicio para obtener eventos locales (festivales, ferias, etc.)"""

    def __init__(self):
        """Inicializa el servicio de eventos locales"""
        self.weather_service = WeatherService()
        self.calendar_service = CalendarService()

    async def get_combined_data(
        self,
        city: str,
        start_date: datetime,
        end_date: datetime,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ) -> Dict:
        """
        Obtiene datos combinados de clima y eventos

        Args:
            city: Ciudad
            start_date: Fecha inicio
            end_date: Fecha fin
            latitude: Latitud (opcional)
            longitude: Longitud (opcional)

        Returns:
            Diccionario con datos combinados
        """
        # Obtener clima
        if latitude and longitude:
            weather_data = await self.weather_service.get_weather_by_coordinates(
                latitude, longitude
            )
        else:
            weather_data = await self.weather_service.get_current_weather(city)

        # Obtener pronóstico
        days_diff = (end_date - start_date).days
        forecast_data = await self.weather_service.get_weather_forecast(
            city, min(days_diff, 5)
        )

        # Obtener eventos del calendario
        try:
            events_data = await self.calendar_service.get_events(start_date, end_date)
        except Exception:
            events_data = []

        # Obtener festivos
        try:
            holidays_data = await self.calendar_service.get_holidays(start_date.year)
        except Exception:
            holidays_data = []

        return {
            "current_weather": weather_data,
            "forecast": forecast_data,
            "events": events_data,
            "holidays": holidays_data,
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat()
            }
        }


# Funciones auxiliares para uso directo

async def get_weather_data(city: str, api_key: Optional[str] = None) -> Dict:
    """Función helper para obtener clima rápidamente"""
    service = WeatherService(api_key)
    return await service.get_current_weather(city)


async def get_forecast_data(
    city: str,
    days: int = 7,
    api_key: Optional[str] = None
) -> List[Dict]:
    """Función helper para obtener pronóstico"""
    service = WeatherService(api_key)
    return await service.get_weather_forecast(city, days)

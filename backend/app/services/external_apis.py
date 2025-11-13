"""
Servicios para integración con APIs externas (Clima y Eventos)
"""
import requests
from datetime import datetime, timedelta
import os


class WeatherService:
    """Servicio para obtener datos del clima usando OpenWeatherMap"""
    
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv('OPENWEATHER_API_KEY', 'demo')
        self.base_url = "https://api.openweathermap.org/data/2.5"
    
    def get_current_weather(self, ciudad="Madrid", pais="ES"):
        """
        Obtener clima actual
        
        Args:
            ciudad: Nombre de la ciudad
            pais: Código del país (ISO 3166)
            
        Returns:
            dict: Datos del clima
        """
        try:
            url = f"{self.base_url}/weather"
            params = {
                'q': f"{ciudad},{pais}",
                'appid': self.api_key,
                'units': 'metric',
                'lang': 'es'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'temperatura': data['main']['temp'],
                    'sensacion_termica': data['main']['feels_like'],
                    'humedad': data['main']['humidity'],
                    'descripcion': data['weather'][0]['description'],
                    'precipitacion': data.get('rain', {}).get('1h', 0),
                    'ciudad': ciudad,
                    'fecha': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            else:
                return self._get_mock_weather(ciudad)
                
        except Exception as e:
            print(f"Error obteniendo clima: {e}")
            return self._get_mock_weather(ciudad)
    
    def get_forecast(self, ciudad="Madrid", pais="ES", dias=7):
        """
        Obtener pronóstico del clima
        
        Args:
            ciudad: Nombre de la ciudad
            pais: Código del país
            dias: Días de pronóstico (máx 5 en versión gratuita)
            
        Returns:
            list: Pronóstico por días
        """
        try:
            url = f"{self.base_url}/forecast"
            params = {
                'q': f"{ciudad},{pais}",
                'appid': self.api_key,
                'units': 'metric',
                'lang': 'es'
            }
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Agrupar por día
                forecast_by_day = {}
                for item in data['list']:
                    fecha = datetime.fromtimestamp(item['dt']).strftime('%Y-%m-%d')
                    
                    if fecha not in forecast_by_day:
                        forecast_by_day[fecha] = {
                            'fecha': fecha,
                            'temperaturas': [],
                            'precipitaciones': [],
                            'descripciones': []
                        }
                    
                    forecast_by_day[fecha]['temperaturas'].append(item['main']['temp'])
                    forecast_by_day[fecha]['precipitaciones'].append(
                        item.get('rain', {}).get('3h', 0)
                    )
                    forecast_by_day[fecha]['descripciones'].append(
                        item['weather'][0]['description']
                    )
                
                # Promediar valores
                forecast = []
                for fecha, datos in list(forecast_by_day.items())[:dias]:
                    forecast.append({
                        'fecha': fecha,
                        'temperatura': round(sum(datos['temperaturas']) / len(datos['temperaturas']), 1),
                        'precipitacion': round(sum(datos['precipitaciones']), 1),
                        'descripcion': datos['descripciones'][0]
                    })
                
                return forecast
            else:
                return self._get_mock_forecast(dias)
                
        except Exception as e:
            print(f"Error obteniendo pronóstico: {e}")
            return self._get_mock_forecast(dias)
    
    def _get_mock_weather(self, ciudad):
        """Datos de clima simulados para demo"""
        return {
            'temperatura': 18.5,
            'sensacion_termica': 17.2,
            'humedad': 65,
            'descripcion': 'parcialmente nublado',
            'precipitacion': 0,
            'ciudad': ciudad,
            'fecha': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'nota': 'Datos simulados (API key no configurada)'
        }
    
    def _get_mock_forecast(self, dias):
        """Pronóstico simulado para demo"""
        forecast = []
        base_temp = 18
        
        for i in range(dias):
            fecha = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
            forecast.append({
                'fecha': fecha,
                'temperatura': round(base_temp + (i % 3) - 1, 1),
                'precipitacion': 0 if i % 3 != 0 else 2.5,
                'descripcion': 'soleado' if i % 3 != 0 else 'lluvia ligera',
                'nota': 'Datos simulados'
            })
        
        return forecast


class EventsService:
    """Servicio para obtener eventos locales"""
    
    def __init__(self):
        self.eventos_espana = self._cargar_eventos_espana()
    
    def _cargar_eventos_espana(self):
        """Cargar eventos y festivos de España"""
        year = datetime.now().year
        
        # Festivos nacionales de España
        eventos = {
            f"{year}-01-01": {"nombre": "Año Nuevo", "tipo": "festivo", "impacto": "alto"},
            f"{year}-01-06": {"nombre": "Día de Reyes", "tipo": "festivo", "impacto": "alto"},
            f"{year}-04-18": {"nombre": "Viernes Santo", "tipo": "festivo", "impacto": "alto"},
            f"{year}-05-01": {"nombre": "Día del Trabajo", "tipo": "festivo", "impacto": "medio"},
            f"{year}-08-15": {"nombre": "Asunción de la Virgen", "tipo": "festivo", "impacto": "medio"},
            f"{year}-10-12": {"nombre": "Fiesta Nacional", "tipo": "festivo", "impacto": "medio"},
            f"{year}-11-01": {"nombre": "Todos los Santos", "tipo": "festivo", "impacto": "medio"},
            f"{year}-12-06": {"nombre": "Día de la Constitución", "tipo": "festivo", "impacto": "medio"},
            f"{year}-12-08": {"nombre": "Inmaculada Concepción", "tipo": "festivo", "impacto": "medio"},
            f"{year}-12-25": {"nombre": "Navidad", "tipo": "festivo", "impacto": "alto"},
            
            # Eventos especiales
            f"{year}-02-14": {"nombre": "San Valentín", "tipo": "comercial", "impacto": "medio"},
            f"{year}-03-19": {"nombre": "Día del Padre", "tipo": "comercial", "impacto": "medio"},
            f"{year}-05-04": {"nombre": "Día de la Madre", "tipo": "comercial", "impacto": "alto"},
            f"{year}-10-31": {"nombre": "Halloween", "tipo": "comercial", "impacto": "bajo"},
        }
        
        return eventos
    
    def get_events(self, fecha_inicio=None, fecha_fin=None):
        """
        Obtener eventos en un rango de fechas
        
        Args:
            fecha_inicio: Fecha de inicio (str o datetime)
            fecha_fin: Fecha de fin (str o datetime)
            
        Returns:
            list: Lista de eventos
        """
        if fecha_inicio is None:
            fecha_inicio = datetime.now()
        if fecha_fin is None:
            fecha_fin = fecha_inicio + timedelta(days=30)
        
        # Convertir a datetime si son strings
        if isinstance(fecha_inicio, str):
            fecha_inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        if isinstance(fecha_fin, str):
            fecha_fin = datetime.strptime(fecha_fin, '%Y-%m-%d')
        
        # Filtrar eventos en el rango
        eventos_filtrados = []
        for fecha_str, evento in self.eventos_espana.items():
            fecha_evento = datetime.strptime(fecha_str, '%Y-%m-%d')
            if fecha_inicio <= fecha_evento <= fecha_fin:
                eventos_filtrados.append({
                    'fecha': fecha_str,
                    **evento
                })
        
        return sorted(eventos_filtrados, key=lambda x: x['fecha'])
    
    def is_event_day(self, fecha):
        """
        Verificar si una fecha es día de evento
        
        Args:
            fecha: Fecha a verificar (str o datetime)
            
        Returns:
            dict: Información del evento o None
        """
        if isinstance(fecha, datetime):
            fecha = fecha.strftime('%Y-%m-%d')
        
        return self.eventos_espana.get(fecha)
    
    def get_upcoming_events(self, dias=7):
        """
        Obtener próximos eventos
        
        Args:
            dias: Número de días a buscar
            
        Returns:
            list: Próximos eventos
        """
        fecha_inicio = datetime.now()
        fecha_fin = fecha_inicio + timedelta(days=dias)
        return self.get_events(fecha_inicio, fecha_fin)


def get_external_data_for_prediction(ciudad="Madrid", pais="ES", dias=7):
    """
    Obtener datos externos (clima y eventos) para predicciones
    
    Args:
        ciudad: Ciudad para el clima
        pais: País
        dias: Días de pronóstico
        
    Returns:
        dict: Datos combinados de clima y eventos
    """
    weather_service = WeatherService()
    events_service = EventsService()
    
    # Obtener pronóstico del clima
    forecast = weather_service.get_forecast(ciudad, pais, dias)
    
    # Obtener eventos
    eventos = events_service.get_upcoming_events(dias)
    eventos_dict = {e['fecha']: e for e in eventos}
    
    # Combinar datos
    external_data = []
    for day_forecast in forecast:
        fecha = day_forecast['fecha']
        evento = eventos_dict.get(fecha)
        
        external_data.append({
            'fecha': fecha,
            'temperatura': day_forecast['temperatura'],
            'precipitacion': day_forecast['precipitacion'],
            'descripcion_clima': day_forecast['descripcion'],
            'es_evento': 1 if evento else 0,
            'evento_nombre': evento['nombre'] if evento else None,
            'evento_impacto': evento['impacto'] if evento else None
        })
    
    return external_data

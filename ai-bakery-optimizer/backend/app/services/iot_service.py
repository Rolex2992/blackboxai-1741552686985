"""
Servicio para integración con sensores IoT vía MQTT
"""
import paho.mqtt.client as mqtt
import json
from typing import Dict, Callable, Optional
from datetime import datetime
import asyncio
from app.core.config import settings


class MQTTService:
    """Servicio para conectar con broker MQTT y recibir datos de sensores"""

    def __init__(
        self,
        broker_host: Optional[str] = None,
        broker_port: Optional[int] = None,
        username: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Inicializa el servicio MQTT

        Args:
            broker_host: Host del broker MQTT
            broker_port: Puerto del broker
            username: Usuario para autenticación
            password: Contraseña para autenticación
        """
        self.broker_host = broker_host or settings.MQTT_BROKER_HOST
        self.broker_port = broker_port or settings.MQTT_BROKER_PORT
        self.username = username or settings.MQTT_USERNAME
        self.password = password or settings.MQTT_PASSWORD

        self.client = mqtt.Client(client_id=f"bakery_optimizer_{datetime.now().timestamp()}")
        self.is_connected = False
        self.subscribed_topics = {}
        self.message_callbacks = {}

        # Configurar callbacks
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

        # Autenticación
        if self.username and self.password:
            self.client.username_pw_set(self.username, self.password)

    def _on_connect(self, client, userdata, flags, rc):
        """Callback cuando se conecta al broker"""
        if rc == 0:
            self.is_connected = True
            print(f"✅ Conectado al broker MQTT: {self.broker_host}:{self.broker_port}")

            # Re-suscribirse a topics si se reconecta
            for topic in self.subscribed_topics:
                client.subscribe(topic)
                print(f"📡 Re-suscrito a: {topic}")
        else:
            print(f"❌ Error conectando al broker MQTT. Código: {rc}")

    def _on_disconnect(self, client, userdata, rc):
        """Callback cuando se desconecta del broker"""
        self.is_connected = False
        if rc != 0:
            print(f"⚠️ Desconectado inesperadamente del broker MQTT. Código: {rc}")

    def _on_message(self, client, userdata, msg):
        """Callback cuando llega un mensaje"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')

            # Intentar parsear como JSON
            try:
                data = json.loads(payload)
            except json.JSONDecodeError:
                data = {"raw": payload}

            # Agregar metadata
            data['_mqtt_metadata'] = {
                'topic': topic,
                'timestamp': datetime.now().isoformat(),
                'qos': msg.qos
            }

            print(f"📥 Mensaje recibido [{topic}]: {data}")

            # Ejecutar callbacks registrados
            if topic in self.message_callbacks:
                for callback in self.message_callbacks[topic]:
                    callback(data)

        except Exception as e:
            print(f"❌ Error procesando mensaje MQTT: {e}")

    def connect(self):
        """Conecta al broker MQTT"""
        try:
            self.client.connect(self.broker_host, self.broker_port, keepalive=60)
            self.client.loop_start()
            print(f"🔄 Conectando a broker MQTT {self.broker_host}:{self.broker_port}...")
        except Exception as e:
            print(f"❌ Error conectando al broker MQTT: {e}")
            raise

    def disconnect(self):
        """Desconecta del broker MQTT"""
        self.client.loop_stop()
        self.client.disconnect()
        self.is_connected = False
        print("🔌 Desconectado del broker MQTT")

    def subscribe(self, topic: str, callback: Optional[Callable] = None, qos: int = 0):
        """
        Suscribe a un topic MQTT

        Args:
            topic: Topic MQTT (puede usar wildcards: +, #)
            callback: Función a ejecutar cuando llega mensaje
            qos: Quality of Service (0, 1, 2)
        """
        self.client.subscribe(topic, qos)
        self.subscribed_topics[topic] = qos

        # Registrar callback
        if callback:
            if topic not in self.message_callbacks:
                self.message_callbacks[topic] = []
            self.message_callbacks[topic].append(callback)

        print(f"📡 Suscrito a topic: {topic} (QoS: {qos})")

    def unsubscribe(self, topic: str):
        """Desuscribe de un topic"""
        self.client.unsubscribe(topic)
        if topic in self.subscribed_topics:
            del self.subscribed_topics[topic]
        if topic in self.message_callbacks:
            del self.message_callbacks[topic]
        print(f"🚫 Desuscrito de topic: {topic}")

    def publish(self, topic: str, payload: Dict, qos: int = 0, retain: bool = False):
        """
        Publica un mensaje en un topic

        Args:
            topic: Topic MQTT
            payload: Datos a enviar (dict, se convierte a JSON)
            qos: Quality of Service
            retain: Retener mensaje en broker
        """
        try:
            payload_json = json.dumps(payload)
            result = self.client.publish(topic, payload_json, qos, retain)

            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"📤 Mensaje publicado en {topic}: {payload}")
            else:
                print(f"❌ Error publicando mensaje. Código: {result.rc}")

        except Exception as e:
            print(f"❌ Error publicando mensaje: {e}")


class BakerySensorManager:
    """Manager para manejar sensores específicos de panadería"""

    def __init__(self, bakery_id: int):
        """
        Inicializa el manager de sensores

        Args:
            bakery_id: ID de la panadería
        """
        self.bakery_id = bakery_id
        self.mqtt_service = MQTTService()
        self.sensor_data = {}

        # Topics para diferentes tipos de sensores
        self.topics = {
            'temperature': f'{settings.MQTT_TOPIC_PREFIX}/{bakery_id}/temperature',
            'humidity': f'{settings.MQTT_TOPIC_PREFIX}/{bakery_id}/humidity',
            'oven': f'{settings.MQTT_TOPIC_PREFIX}/{bakery_id}/oven',
            'storage': f'{settings.MQTT_TOPIC_PREFIX}/{bakery_id}/storage',
            'all': f'{settings.MQTT_TOPIC_PREFIX}/{bakery_id}/#'
        }

    def start(self):
        """Inicia el servicio y suscribe a todos los sensores"""
        self.mqtt_service.connect()

        # Suscribirse a todos los topics de la panadería
        self.mqtt_service.subscribe(
            self.topics['all'],
            callback=self._handle_sensor_data
        )

    def stop(self):
        """Detiene el servicio"""
        self.mqtt_service.disconnect()

    def _handle_sensor_data(self, data: Dict):
        """
        Maneja datos entrantes de sensores

        Args:
            data: Datos del sensor
        """
        topic = data['_mqtt_metadata']['topic']
        sensor_type = topic.split('/')[-1]

        # Almacenar datos
        self.sensor_data[sensor_type] = {
            'value': data.get('value'),
            'unit': data.get('unit'),
            'sensor_id': data.get('sensor_id'),
            'timestamp': data['_mqtt_metadata']['timestamp']
        }

        # Procesamiento específico por tipo
        if sensor_type == 'temperature':
            self._check_temperature_alerts(data)
        elif sensor_type == 'humidity':
            self._check_humidity_alerts(data)

    def _check_temperature_alerts(self, data: Dict):
        """Verifica alertas de temperatura"""
        temp = data.get('value', 0)
        location = data.get('location', 'unknown')

        # Alertas según ubicación
        if location == 'oven' and (temp < 150 or temp > 250):
            print(f"⚠️ ALERTA: Temperatura de horno fuera de rango: {temp}°C")
        elif location == 'storage' and temp > 25:
            print(f"⚠️ ALERTA: Temperatura de almacén muy alta: {temp}°C")

    def _check_humidity_alerts(self, data: Dict):
        """Verifica alertas de humedad"""
        humidity = data.get('value', 0)
        location = data.get('location', 'unknown')

        if location == 'storage' and humidity > 70:
            print(f"⚠️ ALERTA: Humedad de almacén muy alta: {humidity}%")

    def get_latest_data(self, sensor_type: Optional[str] = None) -> Dict:
        """
        Obtiene datos más recientes de sensores

        Args:
            sensor_type: Tipo de sensor específico (opcional)

        Returns:
            Datos del sensor o todos los sensores
        """
        if sensor_type:
            return self.sensor_data.get(sensor_type, {})
        return self.sensor_data

    def publish_command(self, device: str, command: str, params: Dict = None):
        """
        Envía comando a dispositivo IoT

        Args:
            device: Tipo de dispositivo (oven, mixer, etc.)
            command: Comando a ejecutar
            params: Parámetros adicionales
        """
        topic = f'{settings.MQTT_TOPIC_PREFIX}/{self.bakery_id}/commands/{device}'
        payload = {
            'command': command,
            'params': params or {},
            'timestamp': datetime.now().isoformat()
        }

        self.mqtt_service.publish(topic, payload)


# Ejemplo de uso
"""
# Inicializar sensor manager
manager = BakerySensorManager(bakery_id=1)
manager.start()

# Los sensores envían datos automáticamente:
# Topic: bakery/sensors/1/temperature
# Payload: {"sensor_id": "temp_001", "value": 22.5, "unit": "°C", "location": "storage"}

# Obtener datos
temperature_data = manager.get_latest_data('temperature')

# Enviar comando a dispositivo
manager.publish_command('oven', 'set_temperature', {'value': 180})

# Detener cuando termine
manager.stop()
"""

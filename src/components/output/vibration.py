import asyncio
from bleak import BleakClient, BleakScanner
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class Vibration:
    """Cliente BLE para controlar una pulsera de vibración.

    Gestiona la conexión, escaneo, escritura y desconexión
    con un dispositivo BLE de nombre 'pulsera-vibracion'.

    Attributes:
        _device_name (str): Nombre del dispositivo BLE a buscar.
        _write_char_uuid (str): UUID de la característica BLE de escritura.
        _client (BleakClient | None): Cliente BLE activo, None si no conectado.
        _address (str | None): Dirección MAC/UUID del dispositivo, None si no escaneado.
    """

    class TypeVibration(Enum):
        FAST = 1
        SLOW = 2

    def __init__(self):
        """Inicializa la pulsera con configuración por defecto."""
        logger.info("Inicializando pulsera de vibracion")
        self._device_name = "pulsera-vibracion"
        self._write_char_uuid = "EE01"
        self._client = None
        self._address = None
        self._isRunning = False

    async def play_vibration(self, type_vibration):
        """Envía una señal de vibración a la pulsera.

        Args:
            data (int): Valor de vibración a enviar al dispositivo.

        Raises:
            Exception: Si el cliente BLE no está conectado.

        Note:
            Esta función llama a ``write()`` internamente que es async,
            por lo que esta función también debe ser async para usar await.
        """
        logger.info("Enviando señal a pulsera")
        if not self._isRunning:
            self._isRunning = True
            await self.write(type_vibration.value)
            self._isRunning = False

    async def init_ble(self):
        """Inicializa la conexión BLE con el dispositivo.

        Si no se conoce la dirección del dispositivo, realiza un escaneo
        previo para obtenerla. Una vez obtenida, establece la conexión.

        Raises:
            Exception: Si el dispositivo no se encuentra durante el escaneo.

        """
        logger.info("Realizando conexion ble...")
        try:
            if not self._address:
                await self.scan()
        except Exception:
            raise
        self._client = BleakClient(self._address)
        await self._client.connect()
        logger.info(f"Conectado a {self._address}")
        logger.info("Pulsera de vibracion inicializada correctamente")

    async def scan(self):
        """Escanea dispositivos BLE y localiza el dispositivo por nombre.

        Realiza un escaneo BLE durante 5 segundos buscando un dispositivo
        cuyo nombre coincida con ``_device_name``. Si lo encuentra, guarda
        la dirección en ``_address``.

        Returns:
            str: Dirección MAC o UUID del dispositivo encontrado.

        Raises:
            Exception: Si no se encuentra ningún dispositivo con el nombre esperado.
        """
        logger.info(f"Buscando a {self._device_name}")
        devices = await BleakScanner.discover(timeout=5)
        for d in devices:
            if d.name == self._device_name:
                self._address = d.address
                logger.info(f"Encontrado: {d.address}")
                return d.address
        logger.critical(f"Conexion con {self._device_name} fallida")
        raise Exception(f"Dispositivo '{self._device_name}' no encontrado")

    async def write(self, data: int):
        """Escribe datos en la característica BLE del dispositivo.

        Envía el valor proporcionado a la característica definida
        en ``_write_char_uuid`` sin esperar respuesta (Write Without Response).

        Args:
            data (int): Dato a enviar al dispositivo BLE.

        Raises:
            Exception: Si el cliente no está instanciado o no está conectado.
        """
        try:
            if not self._client or not self._client.is_connected:
                logger.warning("Cliente desconectado: Escritura fallida")
                logger.info("Intentando reconexion")
                self.init_ble()
            await self._client.write_gatt_char(self._write_char_uuid, bytes([data]), response=False)
            logger.info(f"Dato enviado: {data}")
        except Exception:
            logger.warning("Excepcion BleakDBusError")
            await self._client.connect()

    async def disconnect(self):
        """Desconecta el cliente BLE del dispositivo.

        Solo actúa si el cliente existe y está actualmente conectado.
        Si ya está desconectado, no hace nada.
        """
        if self._client and self._client.is_connected:
            await self._client.disconnect()
            logger.info(f"Desconexion con {self._device_name}")

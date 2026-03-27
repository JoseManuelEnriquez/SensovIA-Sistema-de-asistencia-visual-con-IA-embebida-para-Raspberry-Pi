from button import Button
import RPi.GPIO as GPIO

class InputInterface:

    # Anotacion: Especificar de las variables gestor y poner las funciones callbacks
    def __init__(self, gestor):
        self.__button_sleep: Button = Button(pin_gpio=3, time=2000)
        self.__button_vol_up: Button = Button(pin_gpio=4, time=0)
        self.__button_vol_down: Button = Button(pin_gpio=5, time=0)
        self.__gestor = gestor

        self.__button_sleep.configurar_interrupcion(GPIO.FALLING, self.__callback_sleep)
        self.__button_vol_up.configurar_interrupcion(GPIO.FALLING, self.__callback_vol_up)
        self.__button_vol_down.configurar_interrupcion(GPIO.FALLING, self.__callback_vol_down)

    def __callback_sleep(self):
        pass

    def __callback_vol_up(self):
        pass

    def __callback_vol_down(self):
        pass


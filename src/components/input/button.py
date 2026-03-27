import RPi.GPIO as GPIO
import time

class Button:
    def __init__(self, pin_gpio: int, time: int):

        self.__ping_gpio = pin_gpio
        self.__time_pulsed = time
        self.__callback = None
        GPIO.setmode(GPIO.BCM)  
        GPIO.setup(self.__ping_gpio, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    def __button_callback(self, pin_gpio: int):
        if self.comprobar_pulsacion():
            self.__callback()   

    def configurar_interrupcion(self, callback):
        GPIO.add_event_detect(self.__ping_gpio, GPIO.FALLING, callback=self.__button_callback, bouncetime=200)
        self.__callback = callback

    def comprobar_pulsacion(self):  
        if self.__time_pulsed == 0:
            return True
        
        init: int = time.time()
        fin: int = time.time()

        while(GPIO.input(self.__ping_gpio) == GPIO.LOW  and fin - init < 3):
            fin: int = time.time()

        if(fin - init >= 2):
            return True
        
        return False


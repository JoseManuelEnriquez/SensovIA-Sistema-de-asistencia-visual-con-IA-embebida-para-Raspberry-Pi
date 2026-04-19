import multiprocessing
from multiprocessing import Queue
from queue import Empty

from components.detection import Detector
from components.events import Event, EventHandler, EventType
from components.output import AlertController
from components.input import InputInterface

def inference(cmd_queue: Queue, event_queue: Queue):
    detector = Detector()
    
    while True:
        try:
            event: Event = cmd_queue.get_nowait()
            if event.type == EventType.TOGGLE_STATE:
                detector.toggle_state()
        except Empty:
            pass

        data = detector.detection()
        if data :
            event_queue.put(Event(EventType.DETECTION, data))

def handler(event_queue: Queue, cmd_detector: Queue, cmd_alerts: Queue):
    event_handler = EventHandler(cmd_detector, cmd_alerts)

    while True:
        event = event_queue.get() # El get es bloqueante
        event_handler.manage_event(event)

def output(cmd_alerts: Queue):
    alert_controller = AlertController()

    while True:
        event = cmd_alerts.get()
        if event.type == EventType.TOGGLE_STATE:
            alert_controller.toggle_state()
        
        elif event.type == EventType.VOL_UP:
            alert_controller.change_vol(EventType.VOL_UP)

        elif event.type == EventType.VOL_DOWN:
            alert_controller.change_vol(EventType.VOL_DOWN)

        elif event.type == EventType.DETECTION:
            data = event.data 
            alert_controller.notify_alerts(data)
        
def main():

    event_queue = Queue()
    cmd_detector = Queue()
    cmd_alerts = Queue()

    input_interface = InputInterface(event_queue=event_queue)

    inference_process = multiprocessing.Process(target=inference, args=(cmd_detector, event_queue,))
    handler_process = multiprocessing.Process(target=handler, args=(event_queue, cmd_detector, cmd_alerts,))
    output_process = multiprocessing.Process(target=output, args=(cmd_alerts,))
    
    inference_process.start()
    handler_process.start()
    output_process.start()

    inference_process.join()
    handler_process.join()
    output_process.join()

if __name__ == "__main__":
    main()
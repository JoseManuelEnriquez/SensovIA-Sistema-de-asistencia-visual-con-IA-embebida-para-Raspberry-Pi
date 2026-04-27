from ultralytics import YOLO

model = YOLO("yolo26n.pt")

model.export(
    format="onnx",
    imgsz=640,
    half=True,
    simplify=True,
    opset=12,
    dynamic=False,
)


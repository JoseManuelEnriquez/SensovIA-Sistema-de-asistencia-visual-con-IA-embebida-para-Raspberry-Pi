from ultralytics import YOLO

model = YOLO("yolo26n.pt")
model.export(
    format="onnx",
    imgsz=640,
    half=True,      # FP16
    simplify=True,
    opset=12,
)

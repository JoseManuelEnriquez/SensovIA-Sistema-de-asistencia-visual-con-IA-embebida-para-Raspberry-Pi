import yaml

def enriquecer_yaml_coco(input_file, output_file):
    try:
        # 1. Leer el archivo YAML original
        with open(input_file, 'r') as f:
            data = yaml.safe_load(f)

        classes = data.get('names', data) # Obtenemos los datos de la etiqueta names.

        # 2. Definir la lógica de peligrosidad
        severity = {
            "grave": ['dining table','chair','traffic light','fire hydrant','bicycle','person','stop sign','bench'],
            "medio": ['couch','potted plant','bottle','skateboard','sports ball','suitcase','handbag','backpack','cat','dog','car','motorcycle','bus','train','truck','boat'],
            "leve": ['toothbrush','hair drier','teddy bear','scissors','vase','clock','book','refrigerator','sink','toaster','oven','microwave','cell phone','keyboard','remote','mouse','laptop','tv','toilet','bed','cake','donut','pizza','hot dog','carrot','broccoli','orange','sandwich','apple','banana','spoon','knife','fork','bowl','cup','wine glass','tennis racket','surfboard','baseball glove','baseball bat','kite','snowboard','skis','sheep','cow','horse','bear','zebra','giraffe','elephant','bird','parking meter','airplane','umbrella','tie','frisbee']
        }

        enriquecido = {}

        # 3. Procesar cada clase y asignar nivel
        # Si 'classes' es un diccionario (id: nombre), iteramos sus valores
        items = classes.items() if isinstance(classes, dict) else enumerate(classes)

        for idx, name in items:
            nivel = "desconocido"
            
            if any(p in name.lower() for p in severity["grave"]):
                nivel = "grave"
            elif any(p in name.lower() for p in severity["medio"]):
                nivel = "medio"
            else:
                nivel = "leve"

            enriquecido[idx] = {
                "nombre": name,
                "riesgo": nivel
            }

        # 4. Guardar el nuevo YAML
        with open(output_file, 'w') as f:
            yaml.dump({"objetos_mapeados": enriquecido}, f, sort_keys=False, default_flow_style=False)
        
        print(f" Archivo guardado con éxito en: {output_file}")

    except FileNotFoundError:
        print(" Error: No se encontró el archivo de entrada.")
    except Exception as e:
        print(f" Ocurrió un error: {e}")

# Ejecución
enriquecer_yaml_coco('objects.yaml', '../src/components/detection/severity.yaml')
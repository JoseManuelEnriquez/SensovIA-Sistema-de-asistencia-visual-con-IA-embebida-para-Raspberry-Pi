from luxonis_ml.nn_archive.archive_generator import ArchiveGenerator
from luxonis_ml.nn_archive.config import CONFIG_VERSION
import json

cfg_path = "/home/jose/workspace/TFG/src/components/detection/model/config.json" # string path to configuration data JSON.
with open(cfg_path, "r") as file:
    cfg_dict = json.load(file)
cfg_dict["config_version"] = CONFIG_VERSION # set config version from luxonis-ml

generator = ArchiveGenerator(
    archive_name="Yolov26n", # string name of the generated archive.
    save_path="/home/jose/workspace/TFG/src/components/detection/model", # string path to where you want to save the archive file.
    cfg_dict=cfg_dict,
    executables_paths=[
        "/home/jose/workspace/TFG/src/components/detection/model/yolo26n.superblob"
        ] # list of string paths to relevant model executables.
    )

generator.make_archive() # archive file is saved to the specified save_path

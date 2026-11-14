from modules.coding import CodingEngine
from modules.general import GeneralEngine

coding_engine = CodingEngine()
general_engine = GeneralEngine(model_name="qwen2.5:1.5b")

ACTIVE_MODULES = [
    coding_engine,
    general_engine,
]
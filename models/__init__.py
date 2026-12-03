from utils.core_utils import MOUDLE
from .code_generator import *
from .livecodebench_model import *
def build_model(args):
    model=MOUDLE.build(args)
    return model
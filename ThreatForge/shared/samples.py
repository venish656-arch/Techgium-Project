from pathlib import Path
from shared.models import Architecture, Plan, Results, Source
ROOT = Path(__file__).resolve().parents[1] / 'fixtures'
def sample(cls):
    return cls.model_validate_json((ROOT / (cls.__name__.lower()+'.json')).read_bytes())
def sources():
    return [Source(filename='demo.c', text=(ROOT/'demo.c').read_text(encoding='utf8'))]

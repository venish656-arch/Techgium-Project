from shared.models import Architecture
from shared.samples import sample
MODE = 'mock'

def extract(filename: str, content: bytes) -> Architecture:
    # Replace only in T2. Return Architecture and change MODE when tested.
    return sample(Architecture)

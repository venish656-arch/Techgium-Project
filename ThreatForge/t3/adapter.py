from shared.models import Architecture, Source, Plan
from shared.samples import sample
MODE = 'mock'

def analyze(architecture: Architecture, sources: list[Source]) -> Plan:
    # Replace only in T3. This placeholder is for the bundled pair only.
    return sample(Plan)

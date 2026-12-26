"""ThreatForge v1.0. All team modules import these classes. Do not copy or edit."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Text = Annotated[str, Field(min_length=1, max_length=500)]
ID = Annotated[str, Field(pattern=r'^[A-Za-z][A-Za-z0-9_-]{0,62}$')]
Ratio = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]
Rating = Annotated[int, Field(ge=1, le=5)]
Protocol = Literal['CAN', 'UART', 'JTAG', 'INTERNAL', 'UNKNOWN']
Kind = Literal['AUTHORIZATION','LENGTH','FRESHNESS','DEBUG_LOCK','INTEGRITY','INPUT_RANGE']
Mode = Literal['mock','implemented']

class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True, revalidate_instances='always')

def ids(rows):
    keys = {x.id for x in rows}
    if len(keys) != len(rows):
        raise ValueError('Duplicate ID in collection')
    return keys

class Component(Model):
    id: ID
    name: Text

class Interface(Component):
    source_id: ID
    target_id: ID
    protocol: Protocol
    data_type: Text | None
    fields: list[Text]
    confidence: Ratio | None

class Architecture(Model):
    version: Literal['1.0']
    components: list[Component]
    interfaces: list[Interface]
    warnings: list[Text]

    @model_validator(mode='after')
    def check(self):
        nodes = ids(self.components)
        ids(self.interfaces)
        for i in self.interfaces:
            if {i.source_id, i.target_id} - nodes:
                raise ValueError('Unknown component in '+i.id)
        return self

class Source(Model):
    model_config = ConfigDict(str_strip_whitespace=False)
    filename: Annotated[str, Field(pattern=r'^[A-Za-z0-9_-]+\.(c|cpp|h)$')]
    text: Annotated[str, Field(min_length=1, max_length=500000)]

class Function(Component):
    filename: Text
    line: Annotated[int, Field(gt=0)]
    protocol: Protocol
    data_type: Text | None
    fields: list[Text]

class Mapping(Model):
    interface_id: ID
    function_id: ID | None
    score: Ratio | None
    status: Literal['matched','review','unmatched']

class Threat(Model):
    id: ID
    interface_id: ID
    stride: Literal['S','T','R','I','D','E']
    title: Text
    likelihood: Rating
    impact: Rating
    risk: Annotated[int, Field(ge=1, le=25)]
    control: Text
    cwe: Annotated[str, Field(pattern=r'^CWE-[0-9]+$')] | None

class Case(Model):
    id: ID
    threat_id: ID
    kind: Kind
    expected: Literal['REJECT','LOCKED']

class Plan(Model):
    version: Literal['1.0']
    functions: list[Function]
    mappings: list[Mapping]
    threats: list[Threat]
    cases: list[Case]
    warnings: list[Text]

    @model_validator(mode='after')
    def check(self):
        fn, threats = ids(self.functions), ids(self.threats)
        ids(self.cases)
        seen, used = set(), set()
        for m in self.mappings:
            if m.interface_id in seen:
                raise ValueError('Duplicate mapping')
            seen.add(m.interface_id)
            if m.status == 'unmatched':
                if m.function_id is not None or m.score is not None:
                    raise ValueError('Unmatched requires two nulls')
            else:
                if m.function_id not in fn or m.function_id in used or m.score is None or m.score < .5:
                    raise ValueError('Bad, reused or low-score function')
                if (m.status == 'matched') != (m.score >= .75):
                    raise ValueError('Wrong mapping band')
                used.add(m.function_id)
        for t in self.threats:
            if t.interface_id not in seen or t.risk != t.likelihood*t.impact:
                raise ValueError('Bad threat reference or risk')
        for c in self.cases:
            if c.threat_id not in threats or (c.kind == 'DEBUG_LOCK') != (c.expected == 'LOCKED'):
                raise ValueError('Bad case reference or expectation')
        return self

class Result(Model):
    case_id: ID
    actual: Literal['REJECT','LOCKED','ACCEPT','UNLOCKED','ERROR']
    status: Literal['PASS','FAIL','ERROR']
    evidence: Text
    duration_ms: Annotated[int, Field(ge=0)]

class Results(Model):
    version: Literal['1.0']
    results: list[Result]

def check_plan(architecture, sources, plan):
    p = Plan.model_validate(plan)
    if {m.interface_id for m in p.mappings} != ids(architecture.interfaces):
        raise ValueError('Expected one mapping per interface')
    files = {s.filename: len(s.text.splitlines()) for s in sources}
    if any(f.line > files.get(f.filename, 0) for f in p.functions):
        raise ValueError('Invalid source reference')
    return p

def check_results(plan, results):
    r = Results.model_validate(results)
    expected = {c.id:c.expected for c in plan.cases}
    if len(r.results)!=len(expected) or {x.case_id for x in r.results}!=set(expected):
        raise ValueError('Missing, repeated or unknown case ID')
    for x in r.results:
        status = 'ERROR' if x.actual=='ERROR' else 'PASS' if x.actual==expected[x.case_id] else 'FAIL'
        if x.status != status:
            raise ValueError('Incorrect verdict')
    return r

class Modes(Model):
    t2: Mode
    t3: Mode
    t4: Mode

class Project(Model):
    version: Literal['1.0']
    project_id: ID
    revision: Annotated[int, Field(ge=1)]
    stage: Literal['REVIEW','ANALYZED','VALIDATED']
    modes: Modes
    architecture: Architecture
    plan: Plan | None
    validation: Results | None

class Review(Model):
    revision: Annotated[int, Field(ge=1)]
    architecture: Architecture

class Run(Model):
    revision: Annotated[int, Field(ge=1)]

class Problem(Model):
    code: Text
    message: Text

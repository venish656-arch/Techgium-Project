"""M8.1 self-authored inputs. Expectations concern structure only."""
from shared.models import Architecture, Source
from shared.samples import sample, sources

NAMES = ("Original demonstration", "Cabin signal", "Identifier formatting",
         "Split files", "Reordered files", "Optional metadata absent",
         "Similar symbols", "Missing association", "Unrelated helper",
         "Console review only alongside lock", "Repeated route", "Mixed confidence",
         "Alternate names", "Empty sources", "C++ declaration", "JSON round trip",
         "No applicable design rule")


def workload(n):
    a = sample(Architecture)
    proto = a.interfaces[0]
    a.interfaces = [proto.model_copy(update={"id": f"Bus{i}", "name": f"CAN signal {i}"})
                    for i in range(n)]
    return a, [Source(filename="signals.c", text="\n".join(
        f"void can_signal_{i}(uint16_t speed) {{}}" for i in range(n)))]


def scenarios():
    records = {}
    for i, name in enumerate(NAMES):
        a, src = sample(Architecture), sources()
        if i:
            src = [Source(filename="cabin.c", text="void can_speed(uint16_t speed) {}"),
                   Source(filename="display.c", text="void uart_status(uint8_t status) {}")]
            a.interfaces[0].id = "Cabin"
            a.interfaces[1].id = "Screen"
        if i == 1:
            a.interfaces, src = a.interfaces[:1], src[:1]
        elif i == 2:
            a.interfaces[0].name = "can_SPEED"
        elif i == 3:
            src[0].filename = "channel.c"
        elif i == 4:
            src[0].filename = "channel.c"
            src.reverse()
        elif i == 5:
            a.interfaces[0].data_type = None
        elif i == 6:
            src[0].text += "\nvoid can_speed_copy(uint16_t speed) {}"
        elif i == 7:
            src.pop()
        elif i == 8:
            src.append(Source(filename="spare.c", text="void idle(void) {}"))
        elif i == 9:
            a.interfaces, src = a.interfaces[1:], src[1:]
        elif i == 10:
            a, src = workload(3)
        elif i == 11:
            a.interfaces[1].name = "Console"
            a.interfaces[1].confidence = .58
            a.interfaces[0].confidence = .96
        elif i == 12:
            a.interfaces[0].id = "Auxiliary"
            src[0].filename = "aux.c"
            a.components[0].id = a.interfaces[0].source_id = "Aux"
        elif i == 13:
            src = []
        elif i == 14:
            src[1].filename = "console.cpp"
        elif i == 15:
            a = Architecture.model_validate_json(a.model_dump_json())
            src = [Source.model_validate_json(x.model_dump_json()) for x in src]
        elif i == 16:
            for x in a.interfaces:
                x.protocol = "UNKNOWN"
        cases = {1:5, 9:1, 10:15, 16:0}.get(i,6)
        records[f"S{i:02}"] = dict(name=name, architecture=a.model_dump(),
            sources=[s.model_dump() for s in src],
            expected=dict(cases=cases, reviews=cases+(0 if i==16 else len(a.interfaces)),
                          mappings=len(a.interfaces), results=cases))
    return records

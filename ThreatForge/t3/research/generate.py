"""Authoring recipe v1. No parser, matcher or policy engine imports."""
import argparse
import json
import random
from pathlib import Path

SEED = 7300
VERSION = "1.0"
# Protocol, displayed concept, alternative spelling, type, primary field.
# The alternative is a semantic annotation, not a prediction.
GROUPS = [
    ("Comfort", [
        ("CAN", "cabin_temperature", "room_temp", "float", "degrees"),
        ("UART", "fan_level", "blower_step", "int", "level"),
        ("INTERNAL", "seat_position", "chair_offset", "short", "position"),
        ("CAN", "air_quality", "purity_index", "int", "quality"),
        ("UART", "vent_angle", "louver_tilt", "float", "angle")]),
    ("Lighting", [
        ("UART", "display_brightness", "panel_light", "int", "brightness"),
        ("CAN", "ambient_light", "surround_glow", "float", "lux"),
        ("INTERNAL", "reading_lamp", "book_led", "int", "enabled"),
        ("UART", "accent_colour", "trim_hue", "short", "hue"),
        ("CAN", "night_mode", "dusk_theme", "int", "active")]),
    ("Audio", [
        ("CAN", "music_volume", "sound_gain", "short", "gain"),
        ("INTERNAL", "track_title", "song_name", "char", "title"),
        ("UART", "radio_station", "tuner_preset", "int", "station"),
        ("CAN", "speaker_balance", "stereo_pan", "float", "balance"),
        ("UART", "play_time", "elapsed_secs", "int", "seconds")]),
    ("Garden", [
        ("INTERNAL", "plant_moisture", "soil_water", "float", "moisture"),
        ("CAN", "battery_percentage", "charge_pct", "int", "percent"),
        ("UART", "outside_temperature", "outdoor_temp", "float", "degrees"),
        ("CAN", "rain_level", "drizzle_amt", "float", "rain"),
        ("INTERNAL", "sun_hours", "daylight_duration", "int", "hours")]),
]


def design(sender, receiver, rows):
    return dict(version="1.0", warnings=[], components=[
        dict(id="From", name=sender), dict(id="To", name=receiver)], interfaces=rows)


def link(key, name, proto, dtype, fields):
    return dict(id=key, name=name, source_id="From", target_id="To",
                protocol=proto, data_type=dtype, fields=fields, confidence=None)


def build():
    rng = random.Random(SEED)
    examples, labels = [], []
    for d in range(1, 7):
        for g, (domain, concepts) in enumerate(GROUPS):
            key = dict(scenario=f"D{d}", architecture=f"D{d}-{domain}")
            rows, definitions = [], []
            keys = rng.sample(range(100, 999), 5)
            for j, (proto, concept, alias, dtype, field) in enumerate(concepts):
                raw = proto.lower() + "_" + concept
                label = fn = raw
                fields = [field]
                args = [field]
                kind = dtype
                reason = concept.replace("_", " ")
                present = True
                if d == 2:
                    words = concept.title().replace("_", "")
                    label, fn = [
                        (proto + " " + concept.replace("_", " "), raw),
                        (proto.lower() + words, raw),
                        (proto.title() + words, raw),
                        (proto + words, proto.lower() + words),
                        (proto + "-" + concept.replace("_", "/"), raw)][j]
                elif d == 3:
                    label = concept.title().replace("_", " ")
                    fn = (proto.lower() + "_" if j in (0, 2, 4) else "") + alias
                elif d == 4:
                    label = raw.replace("_", " ")
                    if j in (0, 4):
                        proto = "UNKNOWN"
                    if j in (1, 4):
                        kind = None
                    if j in (2, 4):
                        fields = []
                    if j == 3:
                        args = [field, "unit"]
                elif d == 5:
                    # Two zones share a generic caption, another pair share a stem.
                    proto, kind, dtype = "CAN", "int", "int"
                    stem = domain.lower()
                    zone = ["left", "right", "front", "rear", "centre"][j]
                    label = "CAN " + stem + [" level", " level", " display",
                                            " display rear", " centre"][j]
                    fn = f"can_{stem}_" + ["level_left", "level_right", "front",
                                          "display_rear", "centre"][j]
                    args = ["value", zone]
                    fields = ["value"] if j in (2, 3) or g % 2 else args
                    reason = f"{zone} {domain} control assigned by the synthetic layout"
                elif d == 6:
                    present = j < [1, 2, 3, 4][g]
                    label = raw.replace("_", " ")
                iid = f"U{keys[j]}"
                rows.append(link(iid, label, proto, kind, fields))
                if present:
                    definitions.append((fn, dtype, args))
                labels.append(dict(**key, interface=iid, target=f"screen.c:{fn}" if present else None,
                                   justification=("Displays " if present else "No handler supplied for ") + reason,
                                   provenance="Codex synthetic v1, no human review"))
            extras = [("draw_icon", "char", ["symbol"]), ("uart_theme", "int", ["index"]),
                      ("can_panel", "float", ["scale"]), ("internal_clock", "long", ["ticks"])]
            if d == 5:
                extras = [(f"can_{domain.lower()}_level", "int", ["value"])]
            definitions.extend(extras[:([1, 4, 1, 3][g] if d == 6 else 1)])
            rng.shuffle(rows)
            rng.shuffle(definitions)
            text = "".join("void " + name + "(" + ", ".join(t + " " + arg for arg in args)
                           + ") {}\n" for name, t, args in definitions)
            examples.append(dict(**key, design=design(domain + " Panel", domain + " Display", rows),
                                 sources=[dict(filename="screen.c", text=text)]))
    return examples, labels


def policies():
    # Context labels are prescribed, never inferred from review engine output.
    cases = []
    for name, sender, target, proto, fields, status, expected in [
        ("speed", "Sensor ECU", "Gateway ECU", "CAN", ["speed"], "matched", "sensor"),
        ("renamed", "Sensor ECU", "Gateway ECU", "CAN", ["speed"], "review", "sensor"),
        ("no link", "Sensor ECU", "Gateway ECU", "CAN", ["speed"], "unmatched", "sensor"),
        ("no field", "Sensor ECU", "Gateway ECU", "CAN", [], "matched", None),
        ("unknown", "Sensor ECU", "Gateway ECU", "UNKNOWN", ["speed"], "matched", None),
        ("wrong end", "Sensor ECU", "Panel", "CAN", ["speed"], "matched", None),
        ("status", "Debug Console", "Gateway ECU", "UART", ["status"], "matched", "debug"),
        ("new caption", "Debug Console", "Gateway ECU", "UART", ["status"], "review", "debug"),
        ("offline", "Debug Console", "Gateway ECU", "UART", ["status"], "unmatched", "debug"),
        ("wrong sender", "Display", "Gateway ECU", "UART", ["status"], "matched", None),
        ("different field", "Debug Console", "Gateway ECU", "UART", ["level"], "matched", None),
        ("different protocol", "Debug Console", "Gateway ECU", "CAN", ["status"], "matched", None),
        ("duplicate labels", "Sensor ECU", "Gateway ECU", "CAN", ["speed"], "matched", "sensor"),
        ("reversed labels", "Sensor ECU", "Gateway ECU", "CAN", ["speed"], "matched", "sensor"),
    ]:
        keys = {"duplicate labels": ["X", "Y"], "reversed labels": ["Y", "X"]}.get(name, ["X"])
        rows = [link(k, "Reading" if len(keys)>1 else name, proto,
                     "int" if name in ("speed", "status") else None, fields) for k in keys]
        cases.append(dict(example=name, design=design(sender, target, rows), status=status,
                          expected={k: expected for k in keys}))
    return cases


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("new_directory", type=Path)
    folder = parser.parse_args().new_directory
    folder.mkdir(parents=True, exist_ok=False)
    examples, labels = build()
    for name, data in [("mapping_benchmark", examples), ("mapping_ground_truth", labels),
                       ("policy_benchmark", policies())]:
        (folder / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n",
                                               encoding="utf8", newline="\n")

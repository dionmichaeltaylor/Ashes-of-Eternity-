"""Read-only checks for a v1 authoring packet."""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from jsonschema import Draft202012Validator


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key!r}")
        result[key] = value
    return result


def reject_constant(token):
    raise ValueError(f"invalid number {token}")


def decimal_number(token):
    value = Decimal(token)
    if abs(value.adjusted()) > 100:
        raise ValueError("numeric exponent outside supported range")
    return int(value) if value == value.to_integral_value() else value


def read(path):
    return json.loads(path.read_text(encoding="utf-8"), parse_float=decimal_number,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def reachable(graph, seeds):
    pending = list(seeds)
    seen = set()
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(graph[node])
    return seen


def check_quest(quest, errors):
    prefix = "quests/" + quest["id"]
    graph = {s["id"]: s["next"] for s in quest["states"]}
    if len(graph) != len(quest["states"]):
        errors.append(f"{prefix}: duplicate state")
        return
    reverse = {key: [] for key in graph}
    ends = set()
    for state in quest["states"]:
        key = state["id"]
        if state["terminal"]:
            ends.add(key)
        if state["terminal"] == bool(graph[key]):
            errors.append(f"{prefix}/{key}: only terminal states must have no exits")
        for target in graph[key]:
            if target not in graph:
                errors.append(f"{prefix}/{key}: unknown target {target}")
                return
            reverse[target].append(key)
    if quest["start"] not in graph:
        errors.append(f"{prefix}: unknown start")
        return
    for key in sorted(graph.keys() - reachable(graph, [quest["start"]])):
        errors.append(f"{prefix}/{key}: unreachable from start")
    for key in sorted(graph.keys() - reachable(reverse, ends)):
        errors.append(f"{prefix}/{key}: no path to terminal")


def validate(packet):
    schema = read(Path(__file__).with_name("schema.json"))
    errors = [f"{e.json_path}: {e.message}"
              for e in Draft202012Validator(schema).iter_errors(packet)]
    if errors:
        return errors
    for group in ("attacks", "effects", "quests"):
        ids = [row["id"] for row in packet[group]]
        if len(ids) != len(set(ids)):
            errors.append(f"{group}: duplicate id")

    totals = dict(instances=0, particles=0, emitters=0)
    for effect in packet["effects"]:
        count = int(effect["instances"])
        totals["instances"] += count
        for metric in ("particles", "emitters"):
            totals[metric] += count * int(effect[metric + "PerInstance"])
    for metric, value in totals.items():
        limit = packet["budget"][metric]
        if value > limit:
            errors.append(f"budget/{metric}: {value} exceeds {limit}")

    effects = {effect["id"] for effect in packet["effects"]}
    for attack in packet["attacks"]:
        prefix = "attacks/" + attack["id"]
        if attack["effect"] not in effects:
            errors.append(f"{prefix}: unknown effect")
        if attack["MinRange"] >= attack["Range"]:
            errors.append(f"{prefix}: MinRange must be below Range")
        hit = attack["WindUp"]
        start = attack["warningStart"]
        if not start < hit <= attack["warningEnd"]:
            errors.append(f"{prefix}: warning must start before and cover first contact")
        if hit - start < attack["minimumLead"]:
            errors.append(f"{prefix}: warning below minimumLead")
    for quest in packet["quests"]:
        check_quest(quest, errors)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(read(args.packet))
    except (OSError, ValueError, RecursionError, ArithmeticError) as error:
        print(f"input: {error}", file=sys.stderr)
        return 2
    for message in sorted(errors):
        print(message, file=sys.stderr)
    if errors:
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Opt-in compact entity rows for Model 1. The public contract stays TypedFactNext /2."""
from functools import lru_cache
import json
import re
from typing import get_args

from app.simulation.geometry_functions import typed_fact_next as facts


WIRE_FORMAT = "compact_refs_v1"
WIRE_VERSION = "r1"
MAX_WIRE_BYTES = 16000
MAX_ROWS = 48
MAX_VALUE_DEPTH = 5
MAX_CONTAINER_ITEMS = 48
_PRIME_LABEL = re.compile(r"[A-Za-z@][A-Za-z0-9_.'′:]*\Z")

_INSTRUCTIONS = """Extract Vietnamese solid-geometry facts as compact_refs_v1 JSON.
Start {"v":"r1"}. In order, include applicable keys l,s,p,d,x,r,g,m,u.
l is the symbolic length unit. All other keys are row lists.
s: [solid_type,solid_id,quote,{"notation":text,...}]. Curved solids may carry radius and height.
p: [kind,quote,{"solid_id":id,"args":{...}}].
d: [kind,described_id,quote,...operands]. midpoint takes a segment; centroid takes a polygon;
orthogonal_projection takes a point and a plane. Refer to a described point as @ followed by its ID.
x: [plane_kind,section_id,quote,{"target_solid_id":id,...}].
r: [kind,relation_id,quote,{operands}].
g: [kind,goal_id,quote,{targets}]. construct_object has target_solid_id; construct_plane_section
has target_section_id; construct_intersection_line has target_planes; highlight_geometry has target_refs.
m: [kind,goal_id,quote,{"goal_type":type,"target":{...},"solid_id":id}]. Use kind measurement
for a measured quantity. Use {"polygon":[point,...]} for an area and {"solid_id":id} for a volume.
u: [kind,unresolved_id,quote,{missing roles}]. Use it for an ambiguous or incomplete request.
Copy every quote verbatim from the problem. Keep conditions, operand order and all requested goals.
Use distinct IDs within each table and reuse the same ID for references. IDs are not labels in the problem.
Extract only stated facts and requested geometry. Do not solve the problem or specify a construction sequence."""


def build_messages(source):
    return [{"role": "system", "content": _INSTRUCTIONS}, {"role": "user", "content": source}]

# Order is part of the wire. Local references use the existing @id, and
# qualified references retain solid_id::point. A solid ID never replaces notation.
_SECTIONS = {
    "s": ("solids", facts.SolidSpec, "solid_type", "solid_id"),
    "p": ("premises", facts.PremiseSpec, "kind", None),
    "d": ("described_points", facts.DescribedPointSpec, "kind", "described_id"),
    "x": ("derived_sections", facts.DerivedPlaneSectionSpecV2, "plane_kind", "section_id"),
    "r": ("relations", facts.GeometricRelationSpecV2, "kind", "relation_id"),
    "g": ("simulation_goals", facts.SimulationGoalSpecV2, "kind", "goal_id"),
    "m": ("math_goals", facts.MathGoalSpecV2, "kind", "goal_id"),
    "u": ("unresolved", facts.UnresolvedSpec, "kind", "unresolved_id"),
}


class WireError(ValueError):
    """An incomplete, oversized or malformed experimental output."""


def _kinds(key):
    _, model, kind_field, _ = _SECTIONS[key]
    if model is facts.PremiseSpec:
        return tuple(sorted({*facts._ARGS_LOI, "right_angle", "base_is_right_triangle"}))
    return get_args(model.model_fields[kind_field].annotation)


def _compact_json(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def encode(payload):
    """Encode a canonical payload for measured fixtures and training labels."""
    spec = facts.parse_typed_fact_next_v2(payload)
    document = {"v": WIRE_VERSION}
    if spec.length_unit is not None:
        document["l"] = spec.length_unit
    for key, (section, _, kind_field, id_field) in _SECTIONS.items():
        rows = []
        for item in getattr(spec, section):
            data = item.model_dump(mode="json", exclude_none=True, exclude_defaults=True)
            quote = data.pop("quote")
            kind = getattr(item, kind_field)
            data.pop(kind_field, None)
            if kind not in _kinds(key):
                raise WireError(f"Unsupported {section} kind: {kind}")
            header = [kind]
            if id_field:
                header.append(data.pop(id_field))
            header.append(quote)
            if key == "d":
                tail = [data[field] for field in facts.DESCRIBED_POINT_FIELDS[kind]]
            else:
                tail = [data] if data else []
            rows.append([*header, *tail])
        if rows:
            document[key] = rows
    if sum(len(document.get(key, [])) for key in _SECTIONS) > MAX_ROWS:
        raise WireError("Too many geometry rows.")
    if len(_compact_json(document).encode("utf-8")) > MAX_WIRE_BYTES:
        raise WireError("Geometry wire length exceeds the limit.")
    return document


def _unique_object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise WireError("Duplicate JSON member.")
    return data


def _finite(_token):
    raise WireError("Non-finite JSON number.")


def _check_values(value, source, depth=0):
    if depth > MAX_VALUE_DEPTH:
        raise WireError("Geometry value nesting exceeds the limit.")
    if isinstance(value, dict):
        if len(value) > MAX_CONTAINER_ITEMS:
            raise WireError("Too many fields in geometry value.")
        for key, item in value.items():
            if key == "quote" and (not isinstance(item, str) or not item.strip() or item not in source):
                raise WireError("Quote does not occur verbatim in the source.")
            _check_values(item, source, depth + 1)
    elif isinstance(value, list):
        if len(value) > MAX_CONTAINER_ITEMS:
            raise WireError("Too many operands in geometry value.")
        for item in value:
            _check_values(item, source, depth + 1)
    elif isinstance(value, float) and not (-1e100 < value < 1e100):
        raise WireError("Geometry number exceeds the supported range.")


def _prime_labels(value):
    if isinstance(value, dict):
        return {key:item if key=="quote" else _prime_labels(item) for key,item in value.items()}
    if isinstance(value, list):
        return [_prime_labels(item) for item in value]
    if isinstance(value, str) and "′" in value and _PRIME_LABEL.fullmatch(value):
        return value.replace("′", "'")
    return value


def _bound_described_graph(rows):
    # Bound the graph before canonical validation traverses dependency paths.
    # Canonical validation still issues the domain and reference verdict.
    edges = {}
    for row in rows:
        point = facts.DescribedPointSpec.model_validate(row)
        edges[point.described_id] = [
            ref.strip()[1:] for ref in point.point_operands() if facts.is_described_ref(ref)
        ]

    frontier = set(edges)
    for _ in range(facts.MAX_DESCRIBED_DEPTH):
        frontier = {child for point in frontier for child in edges[point] if child in edges}
    if frontier:
        raise WireError("Described point dependency depth exceeds the contract limit.")


def lower(source, raw):
    """Validate syntax and lower without filling in premises or asking the parser."""
    if not isinstance(raw, str) or len(raw) > MAX_WIRE_BYTES or len(raw.encode("utf-8")) > MAX_WIRE_BYTES:
        raise WireError("Geometry wire length exceeds the limit.")
    try:
        document = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_finite)
    except (ValueError, RecursionError) as exc:
        raise WireError("Invalid geometry wire JSON.") from exc
    if not isinstance(document, dict) or document.get("v") != WIRE_VERSION:
        raise WireError("Unexpected geometry wire version.")
    fields = ("v", "l", *_SECTIONS)
    if list(document) != [field for field in fields if field in document]:
        raise WireError("Unknown or out-of-order geometry wire fields.")
    out = {"schema_version": facts.TYPED_FACT_NEXT_V2_SCHEMA_VERSION, "problem_text": source}
    if "l" in document:
        out["length_unit"] = document["l"]
    row_count = 0
    for key, (section, model, kind_field, id_field) in _SECTIONS.items():
        rows = document.get(key, [])
        if not isinstance(rows, list):
            raise WireError(f"Expected a geometry row list for {section}.")
        row_count += len(rows)
        if row_count > MAX_ROWS:
            raise WireError("Too many geometry rows.")
        converted = []
        for row in rows:
            head_size = 3 if id_field else 2
            if not isinstance(row, list) or len(row) < head_size or row[0] not in _kinds(key):
                raise WireError(f"Invalid {section} row header.")
            kind = row[0]
            head = {kind_field: kind, "quote": row[head_size - 1]}
            if id_field:
                head[id_field] = row[1]
            tail = row[head_size:]
            if key == "d":
                operands = facts.DESCRIBED_POINT_FIELDS[kind]
                if len(tail) != len(operands):
                    raise WireError(f"Invalid operand count for {kind}.")
                data = dict(zip(operands, tail, strict=True))
            else:
                if len(tail) > 1 or (tail and not isinstance(tail[0], dict)):
                    raise WireError(f"Invalid {section} row fields.")
                data = tail[0] if tail else {}
                if data.keys() & head.keys() or data.keys() - model.model_fields.keys():
                    raise WireError(f"Unknown or repeated {section} row fields.")
            record = {**head, **data}
            _check_values(record, source)
            converted.append(_prime_labels(record))
        if converted:
            out[section] = converted
    _bound_described_graph(out.get("described_points", ()))
    # Canonical validation checks identity, reference positions, types and graph
    # depth. Source Gate still owns source-clause roles, units and assumptions.
    facts.parse_typed_fact_next_v2(out)
    return out


@lru_cache(maxsize=1)
def build_grammar():
    """Constrain each row's kind and all JSON nesting before decoding."""
    def literal(text):
        return json.dumps(text, ensure_ascii=False)

    root = f'root ::= "{{" ws {literal(_compact_json("v"))} sep {literal(_compact_json(WIRE_VERSION))}'
    root += f' (comma {literal(_compact_json("l"))} sep string)?'
    rules = []
    for key, (_, _, _, id_field) in _SECTIONS.items():
        root += f' (comma {literal(_compact_json(key))} sep "[" ws (row-{key} (comma row-{key})*)? "]" ws)?'
        kinds = " | ".join(literal(_compact_json(kind)) for kind in _kinds(key))
        if key == "d":
            alternatives = []
            for kind, operands in facts.DESCRIBED_POINT_FIELDS.items():
                parts = "".join(" comma string" if shape == "pt" else " comma ref-list"
                                for shape in operands.values())
                alternatives.append(f'{literal(_compact_json(kind))} ws comma string comma string{parts}')
            members = " | ".join(alternatives)
        else:
            members = f'({kinds}) ws comma string' + (" comma string" if id_field else "")
            members += " (comma object-4)?"
        rules.append(f'row-{key} ::= "[" ws ({members}) "]" ws')
    root += ' "}" ws'
    primitive = r'''
ws ::= [ \t\r\n]*
comma ::= "," ws
sep ::= ":" ws
string ::= "\"" char* "\"" ws
char ::= [^"\\\x00-\x1f] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F]{4})
scalar ::= string | ("null" | "true" | "false" | "-"? ("0" | [1-9] [0-9]*) ("." [0-9]+)? ([eE] [+-]? [0-9]+)?) ws
ref-list ::= "[" ws string (comma string)* "]" ws
value-0 ::= scalar
'''
    for level in range(1, 5):
        prev = f"value-{level - 1}"
        rules.extend((
            f'value-{level} ::= scalar | "[" ws ({prev} (comma {prev})*)? "]" ws | object-{level}',
            f'object-{level} ::= "{{" ws (string sep {prev} (comma string sep {prev})*)? "}}" ws',
        ))
    return "\n".join((root, primitive.strip(), *rules))

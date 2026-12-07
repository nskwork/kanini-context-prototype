"""The draft format's enums, read from the registry (db/registry.sql) and the database's evaluator (db/api.sql,
kc_api.evaluate_requirements; db/resolver.sql, kc_api.eval_conditions), and the JSON Schema of the intermediate
format the model drafts into (see compiler.py).

Everything is read as text, so no database is needed. If a file's layout changes and an enum comes back empty, the
module stops rather than validating against nothing.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

import jsonschema

from kanini_context.curation.checks import CONDITION_OPS, ELEMENTS, ELEMENT_UNITS, FACTS, KINDS, REGISTRY, TEST_OPS

ROOT = Path(__file__).resolve().parents[1]
SCOPE = json.loads((Path(__file__).resolve().parent / "scope.json").read_text(encoding="utf-8"))


def _fact_values() -> dict[str, list]:
    block = REGISTRY.split("INSERT INTO kc_meta.fact_type VALUES", 1)[1].split(";", 1)[0]
    out = {}
    for name, typ, vals in re.findall(r"\('([a-z_0-9]+)','([a-z_]+)',(NULL|'[^']*')", block):
        out[name] = json.loads(vals[1:-1]) if typ == "enum" and vals != "NULL" else None
    return out


FACT_VALUES = _fact_values()
PROGRAMS = re.findall(r"kc_core\.eid\('program','([a-z_]+)'\)", REGISTRY)
PAYERS = list(dict.fromkeys(re.findall(r"kc_core\.eid\('payer','([a-z_]+)'\)", REGISTRY)))
PLANS = list(dict.fromkeys(re.findall(r"kc_core\.eid\('plan','([a-z-]+)'\)", REGISTRY)))
REGIONS = re.findall(r"kc_core\.eid\('jurisdiction','([A-Z0-9]+)'\),'(?:nation|mac_ab)'", REGISTRY)
STATES = re.findall(r"\('([A-Z]{2})','[A-Z][a-z][A-Za-z ]*'\)", REGISTRY)
JURISDICTIONS = list(dict.fromkeys(REGIONS + STATES))
VALUE_SETS = re.findall(r"kc_core\.eid\('value_set','([^']+)'\)", REGISTRY)
UNITS = sorted(set(ELEMENT_UNITS.values()))
RULE_KINDS = [k for k in KINDS if k != "obligation"]
CONCEPTS = [c["key"] for c in SCOPE["concepts"]]
SCOPE_CODES = [code for c in SCOPE["concepts"] for code in c["codes"]]
ITEM_SCOPES = ["drugs", "all"]
if not (len(TEST_OPS) >= 6 and {"in", "not_in"} <= set(CONDITION_OPS) and len(PROGRAMS) >= 2 and len(JURISDICTIONS) >= 10
        and VALUE_SETS and UNITS and PLANS and PAYERS):
    raise SystemExit(f"schema.py could not read the registry or the evaluator: test ops {TEST_OPS}, condition ops "
                     f"{CONDITION_OPS}, programs {PROGRAMS}, {len(JURISDICTIONS)} places")

LOOKBACK = r"^\d+ (?:day|week|month|year)s?$"


def enums() -> dict:
    """The enums the model must choose from, for the prompt."""
    return {"rule_kind": RULE_KINDS, "test_op": TEST_OPS, "condition_op": CONDITION_OPS, "fact": sorted(FACTS),
            "fact_values": {k: v for k, v in FACT_VALUES.items() if v}, "data_element": sorted(ELEMENTS), "unit": UNITS,
            "program": PROGRAMS, "payer": PAYERS, "plan": PLANS, "jurisdiction": JURISDICTIONS,
            "value_set": VALUE_SETS, "concept": CONCEPTS, "in_scope_code": SCOPE_CODES, "item_scope": ITEM_SCOPES,
            "lookback": "a number and a unit, e.g. '1 month', '365 days'"}


# --- the intermediate format: how the text is written ---------------------------------------------------------------

def _quote(extra: dict | None = None) -> dict:
    return {"type": "object", "required": ["page", "quote"], "additionalProperties": False,
            "properties": {"page": {"type": "integer", "minimum": 1}, "quote": {"type": "string", "minLength": 3},
                           **(extra or {})}}


def intermediate_rule_schema() -> dict:
    test = {"type": "object", "required": ["element", "op", "as_written"], "additionalProperties": False,
            "properties": {"element": {"enum": sorted(ELEMENTS)}, "op": {"enum": TEST_OPS},
                           "value": {"type": ["number", "string", "array", "null"]},
                           "unit": {"enum": UNITS + [None]}, "lookback": {"type": ["string", "null"], "pattern": LOOKBACK},
                           "when": {"enum": ["initial", "continuation", "both"]},
                           "as_written": {"type": "string", "description": "the words of the quote this test comes from"}}}
    group = {"type": "object", "required": ["logic", "tests"], "additionalProperties": False,
             "properties": {"logic": {"enum": ["all", "any"]}, "joined_by": {"type": ["string", "null"]},
                            "tests": {"type": "array", "minItems": 1, "items": test}}}
    hours = {"type": ["object", "null"], "required": ["hours", "quote"], "additionalProperties": False,
             "properties": {"hours": {"type": "integer", "minimum": 1}, "quote": {"type": "string"},
                            "page": {"type": "integer", "minimum": 1}}}
    return {
        "type": "object", "required": ["kind", "page", "quote", "subject"], "additionalProperties": False,
        "properties": {
            "id": {"type": "string"},
            "kind": {"enum": RULE_KINDS},
            "page": {"type": "integer", "minimum": 1},
            "quote": {"type": "string", "minLength": 3},
            "section": {"type": ["string", "null"]}, "item": {"type": ["string", "null"]},
            "quote_continued": {"anyOf": [{"type": "null"}, _quote({"section": {"type": ["string", "null"]}})]},
            "subject": {"type": "object", "additionalProperties": False, "minProperties": 1, "maxProperties": 1,
                        "properties": {"code": {"type": "string", "pattern": r"^HCPCS\|[A-Z]\d{4}$"},
                                       "concept": {"enum": CONCEPTS}, "value_set": {"enum": VALUE_SETS}}},
            "applies_to_codes": {"type": "array", "items": {"type": "string", "pattern": r"^HCPCS\|[A-Z]\d{4}$"}},
            "program": {"enum": PROGRAMS + [None]}, "payer": {"enum": PAYERS + [None]},
            "conditions": {"type": "array", "items": {
                "type": "object", "required": ["fact", "op", "value"], "additionalProperties": False,
                "properties": {"fact": {"enum": sorted(FACTS)}, "op": {"enum": CONDITION_OPS}, "value": {},
                               "as_written": {"type": ["string", "null"]}}}},
            "exceptions": {"type": "array", "items": {
                "type": "object", "required": ["quote", "handled_as"], "additionalProperties": False,
                "properties": {"quote": {"type": "string"}, "page": {"type": ["integer", "null"]},
                               "handled_as": {"enum": ["condition", "exemption_rule", "not_modelled", "reference",
                                                       "out_of_scope"]},
                               "note": {"type": ["string", "null"]}}}},
            "timeframe": {"type": ["object", "null"], "additionalProperties": False,
                          "properties": {"standard": hours, "expedited": hours,
                                         "clock_starts": {"enum": ["receipt", "complete_request", None]}}},
            "approval": {"type": ["object", "null"], "required": ["required"], "additionalProperties": False,
                         "properties": {"required": {"type": "boolean"},
                                        "applies_to": {"enum": ["initial", "continuation", "both", None]},
                                        "submit_via": {"type": ["string", "null"]},
                                        "row_statement": {"anyOf": [{"type": "null"}, _quote()]},
                                        "code_cell": {"anyOf": [{"type": "null"}, _quote()]}}},
            "exemption": {"type": ["object", "null"], "required": ["reason"], "additionalProperties": False,
                          "properties": {"reason": {"enum": KINDS["exemption"]["properties"]["reason"]["enum"]}}},
            "criteria": {"type": ["object", "null"], "required": ["logic", "groups"], "additionalProperties": False,
                         "properties": {"indication": {"type": ["string", "null"]},
                                        "applies_when": {"type": ["string", "null"]},
                                        "logic": {"enum": ["all", "any"]}, "groups": {"type": "array", "items": group},
                                        "not_modelled": {"type": "array", "items": {"type": "string"}},
                                        "wording_note": {"type": ["string", "null"]}}},
            "basis": {"enum": ["stated", "interpreted"]},
            "interpretation": {"type": ["string", "null"]},
            "mapping_confidence": {"type": ["number", "null"]},
            "not_stated": {"type": "array", "items": {"type": "string"}},
        }}


def intermediate_file_schema() -> dict:
    meta_value = {"type": ["object", "null"]}
    return {
        "type": "object", "required": ["rules", "not_drafted"], "additionalProperties": False,
        "properties": {
            "rules": {"type": "array", "items": intermediate_rule_schema()},
            "codes": {"anyOf": [{"type": "null"}, _quote({
                "section": {"type": ["string", "null"]}, "item": {"type": ["string", "null"]},
                "list": {"type": "array", "items": {"type": "object", "required": ["code"], "additionalProperties": False,
                                                    "properties": {"code": {"type": "string", "pattern": r"^HCPCS\|[A-Z]\d{4}$"},
                                                                   "display": {"type": ["string", "null"]}}}},
                "note": {"type": ["string", "null"]}})]},
            "not_drafted": {"type": "object", "additionalProperties": False,
                            "properties": {"codes": {"type": "array", "items": {"type": "string"}},
                                           "reason": {"type": ["string", "null"]},
                                           "rules": {"type": "array", "items": {
                                               "type": "object", "required": ["quote", "reason"],
                                               "additionalProperties": False,
                                               "properties": {"page": {"type": ["integer", "null"]},
                                                              "quote": {"type": "string"}, "reason": {"type": "string"},
                                                              "out_of_scope": {"type": ["string", "null"]}}}}}},
            "metadata": {"type": "object", "additionalProperties": False,
                         "description": "only the values the pinned metadata marks as not computed",
                         "properties": {"authority": meta_value, "edition": meta_value,
                                        "bindings": {"type": ["array", "null"]}, "endpoints": {"type": ["array", "null"]}}},
            "unresolved_refs": {"type": "array", "items": {"type": "object"}},
        }}


def program_entry_schema() -> dict:
    """One CMS program document's entries (B5): each a named prior authorization program."""
    entry = {"type": "object", "required": ["name", "edition", "list_quote"], "additionalProperties": False,
             "properties": {
                 "name": {"type": "string"}, "short_key": {"type": "string", "pattern": r"^[A-Z0-9-]+$"},
                 "citation": {"type": ["string", "null"]},
                 "edition": _quote({"valid_from": {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
                                    "valid_from_basis": {"enum": ["stated", "document_date"]},
                                    "valid_to": {"type": ["string", "null"]}, "label": {"type": ["string", "null"]}}),
                 "places": {"type": "array", "items": {"type": "object", "required": ["jurisdiction"],
                                                       "additionalProperties": False,
                                                       "properties": {"jurisdiction": {"enum": JURISDICTIONS},
                                                                      "valid_from": {"type": ["string", "null"]}}}},
                 "places_quote": {"anyOf": [{"type": "null"}, _quote()]},
                 "list_quote": _quote(), "list_note": {"type": ["string", "null"]},
                 "code_list_document": {"type": ["string", "null"]}}}
    return {"type": "object", "required": ["programs"], "additionalProperties": False,
            "properties": {"programs": {"type": "array", "items": entry},
                           "not_drafted": {"type": "array", "items": {"type": "object"}}}}


def candidate_list_schema() -> dict:
    """Stage A (C1): the candidate rules of a document, and the document's working ledger (C4)."""
    return {"type": "object", "required": ["candidates", "ledger"], "additionalProperties": False, "properties": {
        "candidates": {"type": "array", "items": {
            "type": "object", "required": ["page", "quote", "kind", "in_scope"], "additionalProperties": False,
            "properties": {"page": {"type": "integer", "minimum": 1}, "quote": {"type": "string", "minLength": 3},
                           "kind": {"enum": RULE_KINDS + ["other"]}, "subject": {"type": ["string", "null"]},
                           "in_scope": {"type": "boolean"}, "reason": {"type": ["string", "null"]},
                           "section": {"type": ["string", "null"]}}}},
        "ledger": {"type": "object", "additionalProperties": False, "properties": {
            "defined_terms": {"type": "array", "items": {"type": "object"}},
            "exceptions": {"type": "array", "items": {"type": "object"}},
            "cross_references": {"type": "array", "items": {"type": "object"}}}},
        "code_list": {"anyOf": [{"type": "null"}, _quote({"section": {"type": ["string", "null"]},
                                                         "item": {"type": ["string", "null"]}})]},
        "metadata": {"type": "object"}}}


@lru_cache(maxsize=None)
def _validator(name: str):
    return jsonschema.Draft202012Validator({"file": intermediate_file_schema, "rule": intermediate_rule_schema,
                                           "programs": program_entry_schema, "candidates": candidate_list_schema}[name]())


def validate(obj, name: str = "file") -> list[str]:
    """Schema errors, as short messages for the repair prompt ([] when the object fits)."""
    out = []
    for e in sorted(_validator(name).iter_errors(obj), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in e.absolute_path) or "(top)"
        out.append(f"schema: {where}: {e.message[:200]}")
    return out[:30]


def response_format(name: str) -> dict:
    """JSON output guided by the schema (not strict: the format has optional fields)."""
    schema = {"file": intermediate_file_schema, "rule": intermediate_rule_schema, "programs": program_entry_schema,
              "candidates": candidate_list_schema}[name]()
    return {"type": "json_schema", "json_schema": {"name": f"kc_{name}", "schema": schema, "strict": False}}

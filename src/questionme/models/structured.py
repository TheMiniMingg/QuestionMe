"""Structured output: parse a model's JSON and check it against the requested schema.

``ModelResponse.parsed`` is set only when the output is a JSON object that validates
against ``ModelRequest.response_schema``. Model output is untrusted: it is validated here and
never executed.
"""

from __future__ import annotations

import json
import re
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from questionme.schemas import JSONValue

_FENCE = re.compile(r"^\s*```(?:json)?\s*\n(?P<body>.*?)\n\s*```\s*$", re.DOTALL)


class InvalidSchemaError(ValueError):
    pass


def check_schema(schema: dict[str, JSONValue]) -> None:
    """Raise :class:`InvalidSchemaError` if ``schema`` is not a valid JSON Schema."""
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise InvalidSchemaError(
            f"response_schema is not a valid JSON Schema: {exc.message}"
        ) from None


def parse_structured(text: str, schema: dict[str, JSONValue]) -> dict[str, JSONValue] | None:
    """The JSON object in ``text`` if it validates against ``schema``, else ``None``.

    Accepts bare JSON or one fenced ```json block (local models often add the fence).
    """
    candidate = text.strip()
    fenced = _FENCE.match(candidate)
    if fenced:
        candidate = fenced.group("body")
    try:
        value: Any = json.loads(candidate)
    except (json.JSONDecodeError, RecursionError):
        return None
    if not isinstance(value, dict):
        return None
    validator = Draft202012Validator(schema)
    if next(validator.iter_errors(value), None) is not None:
        return None
    return value


def decode_json_text(value: Any) -> Any:
    """``value`` decoded when it is JSON text for an object or list, else unchanged.

    Providers that cannot express a free-form object in structured output (Anthropic) are
    asked for such a field as JSON text; fields that take free-form objects decode it with
    this in a ``mode="before"`` validator.
    """
    if isinstance(value, str) and value.strip()[:1] in ("{", "["):
        try:
            return json.loads(value)
        except (ValueError, RecursionError):
            return value
    return value


def example_for(schema: dict[str, Any]) -> Any:
    """A small value that satisfies simple schemas (used by the mock provider)."""
    if "const" in schema:
        return schema["const"]
    if schema.get("enum"):
        return schema["enum"][0]
    for key in ("anyOf", "oneOf"):
        if schema.get(key):
            return example_for(schema[key][0])
    if schema.get("allOf"):
        merged: dict[str, Any] = {}
        for part in schema["allOf"]:
            merged.update(part)
        return example_for(merged)
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((k for k in kind if k != "null"), kind[0] if kind else None)
    if kind == "object" or (kind is None and "properties" in schema):
        props: dict[str, Any] = schema.get("properties", {})
        required = schema.get("required", list(props))
        return {name: example_for(props.get(name, {})) for name in required}
    if kind == "array":
        min_items = int(schema.get("minItems", 0))
        item = schema.get("items", {})
        return [example_for(item) for _ in range(min_items)]
    if kind == "string":
        min_len = int(schema.get("minLength", 0))
        return "mock" if min_len <= 4 else "m" * min_len
    if kind == "integer":
        return int(schema.get("minimum", 0))
    if kind == "number":
        return schema.get("minimum", 0)
    if kind == "boolean":
        return False
    if kind == "null":
        return None
    return None

import base64
import binascii
import json
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

from zepp.errors import UnexpectedResponseError

Item = dict[str, Any]
EACH = "*"


class Codec(Enum):
    JSON = "json"
    BASE64_JSON = "base64-json"
    BASE64_BYTES = "base64-bytes"


@dataclass(frozen=True, slots=True)
class Field:
    path: tuple[str, ...]
    codec: Codec


def extract_items(payload: object, path: Sequence[str]) -> list[Item]:
    node = _walk(payload, path)
    if node is None:
        return []
    if not isinstance(node, list) or not all(isinstance(entry, dict) for entry in node):
        raise UnexpectedResponseError(f"expected a list of objects at {'.'.join(path)}")
    return node


def extract_object(payload: object, path: Sequence[str]) -> Item:
    node = _walk(payload, path)
    if not isinstance(node, dict):
        raise UnexpectedResponseError(f"expected an object at {'.'.join(path)}")
    return node


def _walk(payload: object, path: Sequence[str]) -> object:
    node = payload
    for key in path:
        if not isinstance(node, dict) or key not in node:
            raise UnexpectedResponseError(f"missing key {key!r} on path {'.'.join(path)}")
        node = node[key]
    return node


def decode_item(item: Item, fields: Sequence[Field]) -> Item:
    decoded: Any = item
    for field in fields:
        decoded = _decode_at(decoded, field.path, field.codec)
    return dict(decoded)


def decode_value(value: object, codec: Codec) -> object:
    if not isinstance(value, str) or not value:
        return value
    try:
        if codec is Codec.JSON:
            return json.loads(value)
        raw = base64.b64decode(value, validate=True)
        if codec is Codec.BASE64_BYTES:
            return list(raw)
        return json.loads(raw.decode("utf-8"))
    except (ValueError, binascii.Error, UnicodeDecodeError) as error:
        raise UnexpectedResponseError(f"cannot decode {codec.value} value") from error


def _decode_at(node: object, path: tuple[str, ...], codec: Codec) -> object:
    if not path:
        return decode_value(node, codec)
    head, rest = path[0], path[1:]
    if head == EACH:
        return (
            [_decode_at(entry, rest, codec) for entry in node] if isinstance(node, list) else node
        )
    if not isinstance(node, dict) or head not in node:
        return node
    return {**node, head: _decode_at(node[head], rest, codec)}

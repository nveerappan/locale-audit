#!/usr/bin/env python3
"""Compare i18next JSON resources against a reference locale."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


PLACEHOLDER = re.compile(r"\{\{\s*(?:-\s*)?([^{}\s,]+)\s*(?:,[^{}]*)?\}\}")


def pointer(parts: tuple[str, ...]) -> str:
    """Format a path as a quoted JSON Pointer, with the root named explicitly."""
    if not parts:
        return "(root)"
    escaped = [part.replace("~", "~0").replace("/", "~1") for part in parts]
    return json.dumps("/" + "/".join(escaped), ensure_ascii=False)


class ObjectMembers(list):
    """Preserve object members until duplicate checks can include their paths."""


def checked_json(value, path: tuple[str, ...] = ()):
    if isinstance(value, ObjectMembers):
        result = {}
        for key, child in value:
            child_path = (*path, key)
            if key in result:
                raise ValueError(f"duplicate object key at {pointer(child_path)}")
            result[key] = checked_json(child, child_path)
        return result
    if isinstance(value, list):
        return [
            checked_json(child, (*path, str(index)))
            for index, child in enumerate(value)
        ]
    return value


def invalid_constant(constant: str):
    raise ValueError(f"invalid JSON constant {constant}")


def read_locale(path: Path) -> dict:
    try:
        raw = json.loads(
            path.read_text(encoding="utf-8-sig"),
            object_pairs_hook=ObjectMembers,
            parse_constant=invalid_constant,
        )
        locale = checked_json(raw)
        if not isinstance(locale, dict):
            raise ValueError("the locale root must be a JSON object")
        return locale
    except (OSError, ValueError, RecursionError) as error:
        raise ValueError(f"{path}: {error}") from error


def json_type(value) -> str:
    return {
        dict: "object",
        list: "array",
        str: "string",
        bool: "boolean",
        int: "number",
        float: "number",
        type(None): "null",
    }[type(value)]


def compare(reference, target, path: tuple[str, ...] = ()):
    expected_type, actual_type = json_type(reference), json_type(target)
    if expected_type != actual_type:
        yield f"{pointer(path)}: type mismatch (expected {expected_type}, found {actual_type})"
        return

    if isinstance(reference, dict):
        for key in sorted(reference.keys() - target.keys()):
            yield f"{pointer((*path, key))}: missing key"
        for key in sorted(target.keys() - reference.keys()):
            yield f"{pointer((*path, key))}: extra key"
        for key in sorted(reference.keys() & target.keys()):
            yield from compare(reference[key], target[key], (*path, key))
    elif isinstance(reference, list):
        if len(reference) != len(target):
            yield f"{pointer(path)}: array length mismatch (expected {len(reference)}, found {len(target)})"
        for index, (expected, actual) in enumerate(zip(reference, target)):
            yield from compare(expected, actual, (*path, str(index)))
    elif isinstance(reference, str):
        expected = set(PLACEHOLDER.findall(reference))
        actual = set(PLACEHOLDER.findall(target))
        changes = []
        if expected - actual:
            names = ", ".join(sorted(expected - actual))
            changes.append(f"missing {names}")
        if actual - expected:
            names = ", ".join(sorted(actual - expected))
            changes.append(f"extra {names}")
        if changes:
            yield f"{pointer(path)}: interpolation mismatch ({'; '.join(changes)})"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="reference locale JSON file")
    parser.add_argument("targets", type=Path, nargs="+", help="locale JSON files to audit")
    args = parser.parse_args()

    try:
        reference = read_locale(args.reference)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    exit_status = 0
    for target_path in args.targets:
        try:
            target = read_locale(target_path)
            findings = list(compare(reference, target))
        except (ValueError, RecursionError) as error:
            print(f"error: {error}", file=sys.stderr)
            exit_status = 2
            continue

        if findings:
            for finding in findings:
                print(f"{target_path}: {finding}")
            exit_status = max(exit_status, 1)
        else:
            print(f"{target_path}: OK")

    return exit_status


if __name__ == "__main__":
    sys.exit(main())

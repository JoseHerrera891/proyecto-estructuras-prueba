"""Small helpers that collect every validation error instead of stopping."""

import math


class ScenarioError(Exception):
    """Raised with the full list of problems found in a scenario file."""

    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("invalid scenario:\n- " + "\n- ".join(self.errors))


class Checker:
    def __init__(self):
        self.errors = []

    def fail(self, message):
        self.errors.append(message)
        return None

    def raise_if_errors(self):
        if self.errors:
            raise ScenarioError(self.errors)

    def field(self, obj, key, where, default=...):
        if not isinstance(obj, dict):
            return self.fail(f"{where}: expected an object")
        if key not in obj:
            if default is ...:
                return self.fail(f"{where}: missing '{key}'")
            return default
        return obj[key]

    def items(self, obj, key, where):
        value = self.field(obj, key, where)
        if value is None:
            return []
        if not isinstance(value, list):
            self.fail(f"{where}.{key}: expected a list")
            return []
        return value

    def number(self, value, where, positive=False, non_negative=False):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return self.fail(f"{where}: expected a number, got {value!r}")
        if not math.isfinite(value):
            return self.fail(f"{where}: must be finite")
        if positive and value <= 0:
            return self.fail(f"{where}: must be positive")
        if non_negative and value < 0:
            return self.fail(f"{where}: must be >= 0")
        return float(value)

    def integer(self, value, where, positive=False, non_negative=False):
        if isinstance(value, bool) or not isinstance(value, int):
            return self.fail(f"{where}: expected an integer, got {value!r}")
        if positive and value <= 0:
            return self.fail(f"{where}: must be positive")
        if non_negative and value < 0:
            return self.fail(f"{where}: must be >= 0")
        return value

    def identifier(self, value, where, seen):
        if not isinstance(value, str) or not value:
            return self.fail(f"{where}: id must be a non-empty string")
        if value in seen:
            return self.fail(f"{where}: duplicate id '{value}'")
        seen.add(value)
        return value

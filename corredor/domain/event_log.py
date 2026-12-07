"""Chronological log that explains what happened and why."""


class LogEntry:
    __slots__ = ("time", "kind", "message")

    def __init__(self, time, kind, message):
        self.time = time
        self.kind = kind
        self.message = message

    def __str__(self):
        return f"[{self.time:6.1f}s] {self.kind}: {self.message}"


class EventLog:
    def __init__(self, limit=500):
        self.entries = []
        self.limit = limit

    def add(self, time, kind, message):
        entry = LogEntry(time, kind, message)
        self.entries.append(entry)
        if len(self.entries) > self.limit:
            self.entries.pop(0)
        return entry

    def last(self, count):
        return self.entries[-count:]

    def of_kind(self, kind):
        return [e for e in self.entries if e.kind == kind]


class OpResult:
    """Outcome of a user order: accepted, or rejected without side effects."""

    __slots__ = ("ok", "message", "payload")

    def __init__(self, ok, message, payload=None):
        self.ok = ok
        self.message = message
        self.payload = payload

    def __bool__(self):
        return self.ok

    @classmethod
    def fail(cls, message):
        return cls(False, message)

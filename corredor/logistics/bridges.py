"""Bridge collapse and timed reconstruction by a crew of soldiers.

A collapsed bridge needs `rebuild_crew` soldiers standing idle at the base.
While they are missing, the job waits in FIFO order. Once staffed, the crew
is busy (state REBUILDING: no orders, no attacks) for `rebuild_time`
seconds; then the bridge recovers its maximum resistance and the crew is
idle at the base again.

Started jobs live in a min-heap ordered by completion time, so each update
only looks at the earliest one: O(log B) per collapse or rebuild.
"""

from corredor.domain.units import IDLE, REBUILDING
from corredor.structures.min_heap import MinHeap


class BridgeMaintenance:
    def __init__(self, elevated, log, soldiers=None, base_id=None):
        self.elevated = elevated
        self.log = log
        self.soldiers = soldiers if soldiers is not None else {}
        self.base_id = base_id if base_id is not None else elevated.base_id
        self.pending = MinHeap()   # (done_at, conn_id) of staffed jobs
        self.waiting = []          # conn ids waiting for a crew, FIFO
        self.crews = {}            # conn id -> soldier ids rebuilding it

    def register_crossing(self, conn_id, now):
        """A motorbike finished crossing. Returns True if the bridge fell."""
        conn = self.elevated.connection(conn_id)
        if not conn.is_bridge:
            return False
        collapsed = self.elevated.wear_bridge(conn_id)
        if not collapsed:
            self.log.add(now, "bridge", f"{conn_id} worn by motorbike: "
                         f"{conn.resistance}/{conn.max_resistance}")
            return False
        self.log.add(now, "bridge", f"{conn_id} collapsed: no new crossings; "
                     f"rebuild needs {conn.rebuild_crew} soldier(s) idle at base")
        self.waiting.append(conn_id)
        self.staff(now)
        return True

    def idle_at_base(self):
        return sorted(sid for sid, s in self.soldiers.items()
                      if s.state == IDLE and s.position == self.base_id)

    def staff(self, now):
        """Start every waiting rebuild whose crew is available."""
        for conn_id in list(self.waiting):
            conn = self.elevated.connection(conn_id)
            free = self.idle_at_base()
            if len(free) < conn.rebuild_crew:
                continue
            crew = free[:conn.rebuild_crew]
            for sid in crew:
                self.soldiers[sid].state = REBUILDING
            self.crews[conn_id] = crew
            self.waiting.remove(conn_id)
            conn.rebuild_done_at = now + conn.rebuild_time
            self.pending.push((conn.rebuild_done_at, conn_id), conn_id)
            who = ", ".join(crew) or "no crew needed"
            self.log.add(now, "bridge", f"{conn_id} rebuild started ({who}), "
                         f"ready at {conn.rebuild_done_at:.1f}s")

    def update(self, now):
        """Finish due rebuilds, free their crews and staff waiting jobs."""
        restored = []
        while self.pending and self.pending.peek()[0][0] <= now + 1e-9:
            (done_at, _), conn_id = self.pending.pop()
            self.elevated.restore_bridge(conn_id)
            for sid in self.crews.pop(conn_id, []):
                self.soldiers[sid].state = IDLE
            restored.append(conn_id)
            self.log.add(done_at, "bridge", f"{conn_id} rebuilt and enabled again")
        if self.waiting:
            self.staff(now)
        return restored

    def next_rebuild_time(self):
        return self.pending.peek()[0][0] if self.pending else None

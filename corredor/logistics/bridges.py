"""Bridge collapse and timed reconstruction.

Pending rebuilds live in a min-heap ordered by completion time, so each
update only looks at the earliest one: O(log B) per collapse or rebuild.

Design decision: the N-person rebuild crew are engineers that are not part
of the purchasable soldiers; the crew size is shown in the interface.
"""

from corredor.structures.min_heap import MinHeap


class BridgeMaintenance:
    def __init__(self, elevated, log):
        self.elevated = elevated
        self.log = log
        self.pending = MinHeap()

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
        conn.rebuild_done_at = now + conn.rebuild_time
        self.pending.push((conn.rebuild_done_at, conn_id), conn_id)
        self.log.add(now, "bridge", f"{conn_id} collapsed; no new crossings. "
                     f"Rebuild by {conn.rebuild_crew} engineers ready at "
                     f"{conn.rebuild_done_at:.1f}s")
        return True

    def update(self, now):
        """Restore every bridge whose rebuild finished. Returns their ids."""
        restored = []
        while self.pending and self.pending.peek()[0][0] <= now + 1e-9:
            (done_at, _), conn_id = self.pending.pop()
            self.elevated.restore_bridge(conn_id)
            restored.append(conn_id)
            self.log.add(done_at, "bridge", f"{conn_id} rebuilt and enabled again")
        return restored

    def next_rebuild_time(self):
        return self.pending.peek()[0][0] if self.pending else None

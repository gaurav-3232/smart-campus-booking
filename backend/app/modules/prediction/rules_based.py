from __future__ import annotations
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text


class RulesBasedPredictor:
    def __init__(self, db: Session, lookback_weeks: int = 8):
        self.db = db
        self.lookback_weeks = lookback_weeks

    def demand_scores(
        self,
        resource_id: int,
        start: datetime,
        end: datetime,
        slot_minutes: int,
    ) -> dict[datetime, float]:

        lookback_start = start - timedelta(weeks=self.lookback_weeks)

        q = text("""
          SELECT
            EXTRACT(DOW FROM b.start_time)::int AS dow,
            FLOOR(
              (EXTRACT(HOUR FROM b.start_time) * 60
               + EXTRACT(MINUTE FROM b.start_time)) / :slot_minutes
            )::int AS slot_idx,
            COUNT(*)::int AS cnt
          FROM bookings b
          WHERE
            b.resource_id = :rid
            AND b.status IN ('APPROVED','ACTIVE','COMPLETED')
            AND b.start_time >= :lookback_start
            AND b.start_time < :end
          GROUP BY dow, slot_idx;
        """)

        rows = self.db.execute(
            q,
            {
                "rid": resource_id,
                "slot_minutes": slot_minutes,
                "lookback_start": lookback_start,
                "end": end,
            },
        ).mappings().all()

        counts: dict[tuple[int, int], int] = {}
        max_cnt = 0

        for r in rows:
            key = (int(r["dow"]), int(r["slot_idx"]))
            c = int(r["cnt"])
            counts[key] = c
            max_cnt = max(max_cnt, c)

        scores: dict[datetime, float] = {}
        step = timedelta(minutes=slot_minutes)
        cur = start

        if max_cnt == 0:
            while cur < end:
                scores[cur] = 0.0
                cur += step
            return scores

        while cur < end:
            dow = cur.weekday()           # Python: Mon=0
            pg_dow = (dow + 1) % 7        # Postgres: Sun=0
            minutes = cur.hour * 60 + cur.minute
            slot_idx = minutes // slot_minutes

            scores[cur] = counts.get((pg_dow, slot_idx), 0) / max_cnt
            cur += step

        return scores

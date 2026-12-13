from datetime import date, datetime, time, timezone

from ..extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class DictMixin:
    _hidden = ()

    def to_dict(self):
        out = {}
        for c in self.__table__.columns:
            if c.name in self._hidden:
                continue
            v = getattr(self, c.name)
            if isinstance(v, (datetime, date, time)):
                v = v.isoformat()
            elif isinstance(v, bytes):
                continue
            out[c.name] = v
        return out

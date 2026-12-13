"""Small helper that registers list/create/update/delete routes for simple tables."""
from flask import g, request
from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..utils.helpers import (ApiError, audit, body, get_or_404, ok, require, roles_required, to_date, to_int, to_time)

CONVERT = {"str": lambda v, f: str(v).strip(), "int": to_int, "date": to_date, "time": to_time,
           "bool": lambda v, f: bool(v) if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes")}


def register_crud(bp, path, model, fields, *, required=(), write_roles=("admin",), read_roles=("admin", "faculty", "student"),
                  hook=None, serializer=None, scope=None, filters=(), order_by=None, label=None):
    label = label or model.__tablename__
    ser = serializer or (lambda o: o.to_dict())

    def clean(d, partial):
        out = {}
        for name, kind in fields.items():
            if name in d and d[name] not in (None, ""):
                out[name] = CONVERT[kind](d[name], name)
            elif name in d and kind == "str" and name not in required:
                out[name] = None
        if not partial:
            require(d, *required)
        return out

    @roles_required(*read_roles)
    def list_():
        q = model.query
        for f in filters:
            if request.args.get(f) not in (None, ""):
                q = q.filter(getattr(model, f) == request.args[f])
        if scope:
            q = scope(q, g.user)
        if order_by is not None:
            q = q.order_by(*order_by) if isinstance(order_by, (list, tuple)) else q.order_by(order_by)
        return ok([ser(o) for o in q.all()])

    @roles_required(*write_roles)
    def create_():
        data = clean(body(), False)
        if hook: hook(data, None)
        obj = model(**data)
        db.session.add(obj)
        try:
            db.session.flush()
            audit(f"{label}.create", label, obj.id, data)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ApiError("A record with the same unique values already exists, or a reference is invalid", 409)
        return ok(ser(obj), f"{label} created", 201)

    @roles_required(*write_roles)
    def update_(pk):
        obj = get_or_404(model, pk, label)
        data = clean(body(), True)
        if hook: hook(data, obj)
        for k, v in data.items():
            setattr(obj, k, v)
        try:
            audit(f"{label}.update", label, obj.id, data)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ApiError("Update conflicts with an existing record", 409)
        return ok(ser(obj), f"{label} updated")

    @roles_required(*write_roles)
    def delete_(pk):
        obj = get_or_404(model, pk, label)
        try:
            audit(f"{label}.delete", label, pk)
            db.session.delete(obj)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            raise ApiError(f"This {label} is in use and cannot be deleted", 409)
        return ok(message=f"{label} deleted")

    bp.add_url_rule(f"/{path}", f"{path}_list", list_, methods=["GET"])
    bp.add_url_rule(f"/{path}", f"{path}_create", create_, methods=["POST"])
    bp.add_url_rule(f"/{path}/<int:pk>", f"{path}_update", update_, methods=["PUT"])
    bp.add_url_rule(f"/{path}/<int:pk>", f"{path}_delete", delete_, methods=["DELETE"])

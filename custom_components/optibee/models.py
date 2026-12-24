"""Data models for OptiBee API payloads."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class OptiBeeDevice:
    """A Home Assistant device descriptor exported by OptiBee."""

    uid: str
    name: str
    type: str
    identifiers: tuple[str, ...]
    via_device_uid: str | None = None
    manufacturer: str | None = None
    model: str | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "OptiBeeDevice":
        return cls(
            uid=str(data["uid"]),
            name=str(data.get("name") or data["uid"]),
            type=str(data.get("type") or ""),
            identifiers=tuple(str(v) for v in data.get("identifiers", [])),
            via_device_uid=data.get("via_device_uid"),
            manufacturer=data.get("manufacturer"),
            model=data.get("model"),
        )


@dataclass(frozen=True)
class OptiBeeEntity:
    """A Home Assistant entity descriptor exported by OptiBee."""

    unique_id: str
    device_uid: str
    capability_id: str
    name: str
    platform: str
    device_class: str | None = None
    state_class: str | None = None
    unit: str | None = None
    enabled_default: bool = True
    entity_category: str | None = None
    writable: bool = False
    options: tuple[str, ...] = ()
    native_min: float | None = None
    native_max: float | None = None
    native_step: float | None = None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "OptiBeeEntity":
        return cls(
            unique_id=str(data["unique_id"]),
            device_uid=str(data["device_uid"]),
            capability_id=str(data["capability_id"]),
            name=str(data.get("name") or data["capability_id"]),
            platform=str(data["platform"]),
            device_class=data.get("device_class"),
            state_class=data.get("state_class"),
            unit=data.get("unit"),
            enabled_default=bool(data.get("enabled_default", True)),
            entity_category=data.get("entity_category"),
            writable=bool(data.get("writable", False)),
            options=tuple(str(v) for v in data.get("options", [])),
            native_min=_float_or_none(data.get("min")),
            native_max=_float_or_none(data.get("max")),
            native_step=_float_or_none(data.get("step")),
        )


@dataclass(frozen=True)
class OptiBeeState:
    """Latest entity state exported by OptiBee."""

    value: Any
    quality: str | None = None
    timestamp: str | None = None
    # Extra state attributes the gateway attaches (a device's problem sensor
    # lists its open alerts here).
    attributes: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> "OptiBeeState":
        attributes = data.get("attributes")
        return cls(
            value=data.get("value"),
            quality=data.get("quality"),
            timestamp=data.get("ts"),
            attributes=attributes if isinstance(attributes, dict) else {},
        )


_OFF_LIKE = {"off", "false", "no", "closed", "disabled", "standby", "idle"}


def coerce_numeric(value: Any) -> float | int | None:
    """Best-effort conversion of a gateway value for a numeric entity.

    OptiBee points are loosely typed: a relay-backed power point can report the
    string "OFF" instead of 0. Home Assistant rejects such a state on an entity
    that declares a device class, unit or state class, and the resulting
    ValueError is raised while the coordinator notifies its listeners, which
    also stops the remaining entities from updating. An off-like value means the
    measured quantity is zero; anything else non-numeric becomes unknown rather
    than a fabricated number.
    """
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, int | float):
        return value
    if isinstance(value, str):
        text = value.strip()
        try:
            return float(text)
        except ValueError:
            pass
        if text.lower() in _OFF_LIKE:
            return 0
    return None


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

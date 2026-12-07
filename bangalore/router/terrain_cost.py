"""Slope-aware travel time and breathing rate for dose routing.

Before this module, every edge was flat: a walker moved at 1.4 m/s and a cyclist at
6 m/s with a fixed breathing rate, whatever the gradient. On real terrain an uphill
edge takes longer *and* makes you breathe harder, so the inhaled dose
(concentration x ventilation x time) rises twice. This module gives, for an edge
of a given grade (rise / run, from SRTM node elevations):

  speed_factor(mode, grade)        travel speed relative to the flat-ground speed
  ventilation_factor(mode, grade)  minute ventilation relative to flat ground

Walking / jogging: speed from Tobler's hiking function, normalised to 1 on flat
ground; oxygen uptake from the ACSM walking equation VO2 = 3.5 + 0.1 S + 1.8 S G
(S m/min, G grade; ACSM is not defined downhill, so downhill grades are treated as
flat for VO2, a conservative choice). Ventilation scales with VO2.

Cycling: a rider holding the flat-ground power (about 90 W at 6 m/s for 85 kg,
rolling coefficient 0.005, CdA 0.5 m2) is allowed to rise to 1.8x that power on
climbs; speed is the solution of the power balance; on descents speed is capped at
9 m/s and power falls to what is needed (never below 30% of flat). Ventilation
scales with the ACSM leg-cycling VO2 = 7 + 10.8 P / m.

Motorised two-wheelers: unchanged (the engine does the work).
Grades use a 100 m minimum run (SRTM is 30 m and whole-metre, so a 1 m step on a 20 m
segment would read as 5%). All factors are 1 at grade 0, so flat graphs and graphs without elevation behave
exactly as before.
"""
from __future__ import annotations

import math

MAX_GRADE = 0.30
MIN_RUN_M = 100.0  # SRTM is 30 m, whole-metre, with metre-scale noise: grades over shorter runs are mostly noise
_G, _MASS, _CRR, _CDA, _RHO = 9.81, 85.0, 0.005, 0.5, 1.2
_V_FLAT_BIKE, _V_MAX_DOWN, _CLIMB_BOOST, _MIN_POWER = 6.0, 9.0, 1.8, 0.3

_WALK_MODES = {"walking", "pedestrian", "jogger", "jogging"}
_BIKE_MODES = {"cycling", "cyclist", "bike", "bicycle"}


def _clip(grade: float) -> float:
    return max(-MAX_GRADE, min(MAX_GRADE, float(grade)))


def _tobler(grade: float) -> float:
    return math.exp(-3.5 * abs(grade + 0.05))


def _bike_power(v: float, grade: float) -> float:
    return v * _MASS * _G * (_CRR + grade) + 0.5 * _RHO * _CDA * v ** 3


def _bike_speed(grade: float) -> tuple[float, float]:
    """(speed m/s, power W) for a rider on this grade."""
    p_flat = _bike_power(_V_FLAT_BIKE, 0.0)
    if grade >= 0:
        budget = p_flat * (1.0 + (_CLIMB_BOOST - 1.0) * min(1.0, grade / 0.06))
        lo, hi = 0.5, _V_FLAT_BIKE
        if _bike_power(hi, grade) <= budget:
            return hi, _bike_power(hi, grade)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if _bike_power(mid, grade) < budget else (lo, mid)
        return lo, budget
    v = min(_V_MAX_DOWN, _V_FLAT_BIKE * (1.0 + 4.0 * -grade))
    return v, max(_MIN_POWER * p_flat, _bike_power(v, grade))


def speed_factor(mode: str, grade: float) -> float:
    m, g = mode.lower(), _clip(grade)
    if m in _WALK_MODES:
        return _tobler(g) / _tobler(0.0)
    if m in _BIKE_MODES:
        return _bike_speed(g)[0] / _V_FLAT_BIKE
    return 1.0


def ventilation_factor(mode: str, grade: float) -> float:
    m, g = mode.lower(), _clip(grade)
    if m in _WALK_MODES:
        s0 = 1.4 * 60.0
        s = s0 * speed_factor(m, g)
        return (3.5 + 0.1 * s + 1.8 * s * max(g, 0.0)) / (3.5 + 0.1 * s0)
    if m in _BIKE_MODES:
        p = _bike_speed(g)[1]
        return (7.0 + 10.8 * p / _MASS) / (7.0 + 10.8 * _bike_power(_V_FLAT_BIKE, 0.0) / _MASS)
    return 1.0


def edge_grade(z_from: float | None, z_to: float | None, length_m: float) -> float:
    if z_from is None or z_to is None or not (math.isfinite(z_from) and math.isfinite(z_to)):
        return 0.0
    return _clip((z_to - z_from) / max(MIN_RUN_M, length_m))

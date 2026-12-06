#!/usr/bin/env python3
"""Source-unit-checked ERA5 derived quantities for future validated samples."""
import math


def wind_from_uv(u_east_m_s, v_north_m_s):
    """Return speed, meteorological FROM bearing and transport TO bearing.

    Wind bearings are clockwise degrees from true north. Calm wind has no
    defined direction, represented as None rather than an invented zero.
    """
    speed = math.hypot(u_east_m_s, v_north_m_s)
    if speed == 0:
        return 0.0, None, None
    from_degrees = (math.degrees(math.atan2(-u_east_m_s, -v_north_m_s)) + 360.0) % 360.0
    return speed, from_degrees, (from_degrees + 180.0) % 360.0


def relative_humidity_from_kelvin(air_temperature_k, dew_point_k):
    """Magnus over-water estimate; caller retains and QA-checks raw result.

    This is a proposed derivation for sampled ERA5 K units. No clipping is
    applied. The source units and formula must be confirmed on the CDS file.
    """
    if air_temperature_k <= 0 or dew_point_k <= 0:
        raise ValueError("Kelvin temperature must be positive")
    t = air_temperature_k - 273.15
    td = dew_point_k - 273.15
    return 100.0 * math.exp(17.625 * td / (243.04 + td) - 17.625 * t / (243.04 + t))

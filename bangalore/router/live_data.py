"""Live Bengaluru air-quality and weather feed with provenance.

Every refresh pulls from up to four sources and records, for each one, whether it
answered, how many points it gave and when. The app shows this so a reader always
knows where the numbers on the map came from and how old they are.

  OpenAQ v3      ground monitors (CPCB / KSPCB), needs OPENAQ_API_KEY
  WAQI (aqicn)   ground monitors, needs AQICN_TOKEN; PM2.5 AQI converted back to ug/m3
  Open-Meteo AQ  CAMS model PM2.5 on a 3x3 grid over the city, no key
  Open-Meteo     current wind, temperature, humidity, pressure, no key

If every source fails, the last good snapshot on disk is used (mode "cached"); if
there is none, the bundled research snapshot (mode "offline").
"""
from __future__ import annotations

import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx

from router.geo import haversine_m
from shared.config import get_settings

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = ROOT / "data/live/latest_snapshot.json"
OFFLINE_PATH = ROOT / "router/assets/offline_snapshot.json"
STATION_META = ROOT / "data/raw/stations/meta.parquet"

USER_AGENT = "toxicity-nav-bengaluru/1.0 (research prototype)"
STALE_AFTER = timedelta(hours=6)

# WAQI publishes US EPA AQI sub-indices; invert them with the EPA PM2.5 breakpoints it uses.
_PM25_AQI_BREAKPOINTS = [
	(0, 50, 0.0, 12.0), (51, 100, 12.1, 35.4), (101, 150, 35.5, 55.4),
	(151, 200, 55.5, 150.4), (201, 300, 150.5, 250.4), (301, 500, 250.5, 500.4),
]


def pm25_from_us_aqi(aqi: float) -> float:
	aqi = max(0.0, float(aqi))
	for a_lo, a_hi, c_lo, c_hi in _PM25_AQI_BREAKPOINTS:
		if aqi <= a_hi:
			return c_lo + (aqi - a_lo) * (c_hi - c_lo) / (a_hi - a_lo)
	return 500.4


def _now() -> datetime:
	return datetime.now(UTC)


def _iso(dt: datetime | None) -> str | None:
	return dt.astimezone(UTC).isoformat(timespec="seconds") if dt else None


def _parse_time(value: Any) -> datetime | None:
	if not value:
		return None
	try:
		dt = datetime.fromisoformat(str(value))
	except ValueError:
		return None
	if dt.tzinfo is None:
		dt = dt.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))  # Open-Meteo local IST
	return dt


def _source(sid: str, name: str, url: str, kind: str) -> dict[str, Any]:
	return {"id": sid, "name": name, "url": url, "kind": kind, "status": "pending", "detail": "",
			"points": 0, "fetched_at": None, "latest_observation": None}


def _station_meta() -> list[dict[str, Any]]:
	if not STATION_META.exists():
		return []
	try:
		import pandas as pd

		table = pd.read_parquet(STATION_META)
	except Exception as exc:  # noqa: BLE001 - fall back on any failure
		logger.warning("station metadata unreadable: %s", exc)
		return []
	rows = []
	for rec in table.to_dict("records"):
		sensors = rec.get("sensors") or {}
		rows.append({"id": int(rec["id"]), "name": str(rec["name"]), "lat": float(rec["lat"]), "lon": float(rec["lon"]),
					 "sensors": {k: int(v) for k, v in sensors.items() if v is not None and not pd.isna(v)}})
	return rows


class LiveAirService:
	def __init__(self, refresh_minutes: float | None = None) -> None:
		settings = get_settings()
		self.settings = settings
		self.refresh_minutes = float(refresh_minutes or settings.ingestion_refresh_minutes or 15)
		lat0, lon0, lat1, lon1 = settings.grid_bbox_tuple
		self.bbox = (lat0, lon0, lat1, lon1)
		self._snapshot: dict[str, Any] | None = None
		self._history: list[dict[str, Any]] = []
		self._lock = threading.Lock()
		self._refresh_lock = threading.Lock()
		self._stop = threading.Event()
		self._thread: threading.Thread | None = None
		self._next_refresh: datetime | None = None
		self.version = 0

	# ── public ──────────────────────────────────────────────────────────
	def start(self) -> None:
		if self._thread is not None:
			return
		self._snapshot = self._load_cached() or self._load_offline()
		self._thread = threading.Thread(target=self._loop, name="live-air", daemon=True)
		self._thread.start()

	def stop(self) -> None:
		self._stop.set()

	def snapshot(self) -> dict[str, Any]:
		with self._lock:
			if self._snapshot is None:
				self._snapshot = self._load_cached() or self._load_offline()
			snap = dict(self._snapshot)
		snap["next_refresh_at"] = _iso(self._next_refresh)
		snap["refresh_minutes"] = self.refresh_minutes
		return snap

	def history(self) -> list[dict[str, Any]]:
		with self._lock:
			return list(self._history)

	def refresh(self) -> dict[str, Any]:
		with self._refresh_lock:
			snap = self._fetch_all()
			with self._lock:
				self._snapshot = snap
				self.version += 1
				if snap.get("city_pm25") is not None:
					self._history.append({"t": snap["fetched_at"], "pm25": snap["city_pm25"], "mode": snap["mode"]})
					self._history = self._history[-96:]
			return snap

	def set_snapshot(self, snap: dict[str, Any]) -> None:
		"""Inject a snapshot (tests, offline demos)."""
		with self._lock:
			self._snapshot = snap
			self.version += 1

	# ── loop ────────────────────────────────────────────────────────────
	def _loop(self) -> None:
		while not self._stop.is_set():
			try:
				self.refresh()
			except Exception:
				logger.exception("live refresh failed")
			self._next_refresh = _now() + timedelta(minutes=self.refresh_minutes)
			self._stop.wait(self.refresh_minutes * 60)

	# ── fetching ────────────────────────────────────────────────────────
	def _fetch_all(self) -> dict[str, Any]:
		started = _now()
		with (
			httpx.Client(timeout=12.0, headers={"User-Agent": USER_AGENT}, follow_redirects=True) as client,
			ThreadPoolExecutor(max_workers=4) as pool,
		):
			f_openaq = pool.submit(self._fetch_openaq, client)
			f_waqi = pool.submit(self._fetch_waqi, client)
			f_cams = pool.submit(self._fetch_open_meteo_aq, client)
			f_wx = pool.submit(self._fetch_weather, client)
			openaq, waqi, cams, weather = f_openaq.result(), f_waqi.result(), f_cams.result(), f_wx.result()

		sources = [openaq[0], waqi[0], cams[0], weather[0]]
		ground = _dedupe_ground(openaq[1] + waqi[1])
		points = ground + cams[1]
		weather_obs = weather[1]

		if not points:
			cached = self._load_cached()
			base = cached or self._load_offline()
			base = dict(base)
			base["mode"] = "cached" if cached else "offline"
			base["sources"] = sources
			base["last_attempt_at"] = _iso(started)
			base["notice"] = ("No live source answered. Showing the last good snapshot from "
							  f"{cached['fetched_at']}." if cached else
							  "No live source answered and no earlier snapshot exists. Showing the bundled research snapshot.")
			if weather_obs:
				base["weather"] = weather_obs
			return base

		snap = {
			"fetched_at": _iso(started),
			"last_attempt_at": _iso(started),
			"mode": "live" if ground else "model-only",
			"notice": None if ground else "No ground monitor answered (add OPENAQ_API_KEY or AQICN_TOKEN to bangalore/.env). Using the CAMS model field only.",
			"points": points,
			"weather": weather_obs or (self._snapshot or {}).get("weather") or self._load_offline().get("weather"),
			"sources": sources,
		}
		snap["city_pm25"] = _city_mean(points)
		self._save_cached(snap)
		return snap

	def _fetch_openaq(self, client: httpx.Client) -> tuple[dict, list[dict]]:
		src = _source("openaq", "OpenAQ v3 ground monitors (CPCB/KSPCB)", "https://api.openaq.org/v3", "ground")
		key = self.settings.openaq_api_key
		if not key:
			src.update(status="skipped", detail="OPENAQ_API_KEY not set in bangalore/.env")
			return src, []
		stations = [s for s in _station_meta() if s["sensors"].get("pm25")]
		if not stations:
			src.update(status="skipped", detail="no station metadata with PM2.5 sensors")
			return src, []
		points: list[dict] = []
		errors = 0
		for st in stations:
			try:
				r = client.get(f"https://api.openaq.org/v3/locations/{st['id']}/latest", headers={"X-API-Key": key})
				r.raise_for_status()
				by_sensor = {int(row["sensorsId"]): row for row in r.json().get("results", [])}
			except Exception:  # noqa: BLE001 - fall back on any failure
				errors += 1
				continue
			obs: dict[str, Any] = {}
			when = None
			for param, sensor_id in st["sensors"].items():
				row = by_sensor.get(int(sensor_id))
				if not row:
					continue
				t = _parse_time((row.get("datetime") or {}).get("utc"))
				if t is None or _now() - t > STALE_AFTER:
					continue
				obs[param] = float(row.get("value"))
				when = max(when, t) if when else t
			if obs.get("pm25") is None or obs["pm25"] < 0:
				continue
			points.append({"id": f"openaq:{st['id']}", "name": st["name"], "lat": st["lat"], "lon": st["lon"],
						   "pm25": obs["pm25"], "no2": obs.get("no2"), "pm10": obs.get("pm10"),
						   "source": "openaq", "kind": "ground", "observed_at": _iso(when)})
		_finish(src, points, f"{len(points)} of {len(stations)} monitors reported PM2.5 in the last 6 h" + (f"; {errors} requests failed" if errors else ""))
		return src, points

	def _fetch_waqi(self, client: httpx.Client) -> tuple[dict, list[dict]]:
		src = _source("waqi", "WAQI / aqicn.org ground monitors", "https://api.waqi.info", "ground")
		token = self.settings.aqicn_token
		if not token:
			src.update(status="skipped", detail="AQICN_TOKEN not set in bangalore/.env")
			return src, []
		lat0, lon0, lat1, lon1 = self.bbox
		try:
			r = client.get("https://api.waqi.info/v2/map/bounds", params={"latlng": f"{lat0},{lon0},{lat1},{lon1}", "networks": "all", "token": token})
			r.raise_for_status()
			body = r.json()
			if body.get("status") != "ok":
				raise RuntimeError(str(body.get("data")))
			stations = body.get("data", [])[:40]
		except Exception as exc:  # noqa: BLE001 - fall back on any failure
			src.update(status="error", detail=f"station list failed: {exc}", fetched_at=_iso(_now()))
			return src, []
		points: list[dict] = []
		for st in stations:
			try:
				fr = client.get(f"https://api.waqi.info/feed/@{st['uid']}/", params={"token": token})
				data = fr.json().get("data", {})
				iaqi = data.get("iaqi", {})
				pm_aqi = (iaqi.get("pm25") or {}).get("v")
				if pm_aqi is None:
					continue
				t = _parse_time((data.get("time") or {}).get("iso"))
				if t is None or _now() - t > STALE_AFTER:
					continue
				geo = (data.get("city") or {}).get("geo") or [st.get("lat"), st.get("lon")]
				points.append({"id": f"waqi:{st['uid']}", "name": (data.get("city") or {}).get("name") or (st.get("station") or {}).get("name", "WAQI station"),
							   "lat": float(geo[0]), "lon": float(geo[1]), "pm25": round(pm25_from_us_aqi(pm_aqi), 1),
							   "no2": (iaqi.get("no2") or {}).get("v"), "pm10": None, "aqi": pm_aqi,
							   "source": "waqi", "kind": "ground", "observed_at": _iso(t)})
			except (KeyError, TypeError, ValueError, IndexError):
				continue  # skip a malformed station record
		_finish(src, points, f"{len(points)} of {len(stations)} stations had a PM2.5 reading in the last 6 h (US AQI converted to ug/m3)")
		return src, points

	def _grid(self) -> list[tuple[float, float]]:
		lat0, lon0, lat1, lon1 = self.bbox
		return [(lat0 + (lat1 - lat0) * i / 2, lon0 + (lon1 - lon0) * j / 2) for i in range(3) for j in range(3)]

	def _fetch_open_meteo_aq(self, client: httpx.Client) -> tuple[dict, list[dict]]:
		src = _source("open-meteo-aq", "Open-Meteo Air Quality (CAMS model)", self.settings.open_meteo_aq_url, "model")
		grid = self._grid()
		try:
			r = client.get(self.settings.open_meteo_aq_url, params={
				"latitude": ",".join(f"{a:.4f}" for a, _ in grid), "longitude": ",".join(f"{b:.4f}" for _, b in grid),
				"current": "pm2_5,pm10,nitrogen_dioxide", "timezone": "Asia/Kolkata"})
			r.raise_for_status()
			body = r.json()
			rows = body if isinstance(body, list) else [body]
		except Exception as exc:  # noqa: BLE001 - fall back on any failure
			src.update(status="error", detail=str(exc)[:200], fetched_at=_iso(_now()))
			return src, []
		points = []
		for k, row in enumerate(rows):
			cur = row.get("current") or {}
			if cur.get("pm2_5") is None:
				continue
			points.append({"id": f"cams:{k}", "name": f"CAMS grid cell {k + 1}", "lat": float(row.get("latitude", grid[k][0])),
						   "lon": float(row.get("longitude", grid[k][1])), "pm25": float(cur["pm2_5"]),
						   "no2": cur.get("nitrogen_dioxide"), "pm10": cur.get("pm10"),
						   "source": "open-meteo-aq", "kind": "model", "observed_at": _iso(_parse_time(cur.get("time")))})
		_finish(src, points, f"{len(points)} grid points")
		return src, points

	def _fetch_weather(self, client: httpx.Client) -> tuple[dict, dict | None]:
		src = _source("open-meteo-weather", "Open-Meteo weather", self.settings.open_meteo_forecast_url, "weather")
		try:
			r = client.get(self.settings.open_meteo_forecast_url, params={
				"latitude": self.settings.bangalore_lat, "longitude": self.settings.bangalore_lon,
				"current": "wind_speed_10m,wind_direction_10m,wind_gusts_10m,temperature_2m,relative_humidity_2m,surface_pressure",
				"wind_speed_unit": "ms", "timezone": "Asia/Kolkata"})
			r.raise_for_status()
			cur = r.json().get("current") or {}
		except Exception as exc:  # noqa: BLE001 - fall back on any failure
			src.update(status="error", detail=str(exc)[:200], fetched_at=_iso(_now()))
			return src, None
		weather = {k: cur.get(k) for k in ("wind_speed_10m", "wind_direction_10m", "wind_gusts_10m", "temperature_2m", "relative_humidity_2m", "surface_pressure")}
		weather.update(source="open-meteo-weather", observed_at=_iso(_parse_time(cur.get("time"))))
		src.update(status="ok", points=1, detail="current conditions at the city centre", fetched_at=_iso(_now()), latest_observation=weather["observed_at"])
		return src, weather

	# ── persistence ─────────────────────────────────────────────────────
	def _save_cached(self, snap: dict[str, Any]) -> None:
		try:
			CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
			tmp = CACHE_PATH.with_suffix(".tmp")
			tmp.write_text(json.dumps(snap, indent=1))
			tmp.replace(CACHE_PATH)
		except OSError as exc:
			logger.warning("could not cache snapshot: %s", exc)

	def _load_cached(self) -> dict[str, Any] | None:
		try:
			snap = json.loads(CACHE_PATH.read_text())
			snap["mode"] = "cached"
			snap["notice"] = f"Showing the last good snapshot from {snap.get('fetched_at')} until the next refresh."
			return snap
		except (OSError, ValueError):
			return None

	def _load_offline(self) -> dict[str, Any]:
		snap = json.loads(OFFLINE_PATH.read_text())
		snap["mode"] = "offline"
		return snap


def _finish(src: dict, points: list[dict], detail: str) -> None:
	src["fetched_at"] = _iso(_now())
	src["points"] = len(points)
	src["status"] = "ok" if points else "empty"
	src["detail"] = detail
	times = [p["observed_at"] for p in points if p.get("observed_at")]
	src["latest_observation"] = max(times) if times else None


def _dedupe_ground(points: list[dict]) -> list[dict]:
	"""Two networks often report the same monitor: keep the fresher of any pair within 400 m."""
	kept: list[dict] = []
	for p in sorted(points, key=lambda q: q.get("observed_at") or "", reverse=True):
		if any(haversine_m(p["lat"], p["lon"], k["lat"], k["lon"]) < 400 for k in kept):
			continue
		kept.append(p)
	return kept


def _city_mean(points: list[dict]) -> float | None:
	ground = [p["pm25"] for p in points if p.get("kind") == "ground"]
	vals = ground or [p["pm25"] for p in points]
	return round(sum(vals) / len(vals), 1) if vals else None


_SERVICE: LiveAirService | None = None


def get_service() -> LiveAirService:
	global _SERVICE
	if _SERVICE is None:
		_SERVICE = LiveAirService()
	return _SERVICE


def wait_for_first_refresh(service: LiveAirService, timeout_s: float = 0.0) -> None:
	deadline = time.time() + timeout_s
	while time.time() < deadline and service.version == 0:
		time.sleep(0.1)

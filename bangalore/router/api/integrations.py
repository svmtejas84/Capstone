"""Accounts, Strava endpoints and GPS-track exposure.

  GET  /auth/config                             is Google sign-in set up? (web client ID)
  POST /auth/google                             exchange a Google ID token for a session
  GET  /auth/me                                 the signed-in user
  DELETE /auth/me                               delete the account and its trips
  GET  /trips  POST /trips                      the signed-in user's trip history

  POST /exposure/track                          PM2.5 dose along a recorded trip
  GET  /integrations/strava/status              configured? connected? who?
  GET  /integrations/strava/authorize           sign-in URL (web or Android)
  GET  /integrations/strava/callback            web sign-in lands here, then back to /settings
  POST /integrations/strava/exchange            Android app hands over the one-time code
  POST /integrations/strava/disconnect
  POST /integrations/strava/upload              upload a finished trip as GPX
  GET  /integrations/strava/uploads/{id}        poll an upload until Strava has made the activity
  GET  /integrations/strava/activities          recent activities
  GET  /integrations/strava/activities/{id}/exposure   what you breathed on that activity
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from router import accounts, strava
from router.api.dependencies import live_service, network
from router.exposure import current_field
from router.track_exposure import track_exposure

router = APIRouter()


class TrackPoint(BaseModel):
	lat: float
	lon: float
	t: float = Field(description="epoch seconds")
	alt: float | None = None


class TrackRequest(BaseModel):
	mode: str = "jogger"
	points: list[TrackPoint]


class ExchangeRequest(BaseModel):
	code: str
	scope: str | None = None


class UploadRequest(BaseModel):
	name: str = "Fudge Routing trip"
	description: str = ""
	mode: str
	points: list[TrackPoint]
	commute: bool = True


class GoogleSignIn(BaseModel):
	id_token: str


class TripRecord(BaseModel):
	name: str
	mode: str
	start: float
	end: float
	distance_m: float
	dose_ug: float
	mean_pm25: float | None = None
	simulated: bool = False


def _user(authorization: str | None) -> dict[str, Any]:
	token = authorization.split(" ", 1)[1] if authorization and authorization.lower().startswith("bearer ") else None
	try:
		return accounts.session_user(token)
	except accounts.AuthError as exc:
		raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@router.get("/auth/config")
def auth_config() -> dict[str, Any]:
	cid = accounts.client_id()
	return {"google_client_id": cid or None, "enabled": bool(cid)}


@router.post("/auth/google")
def auth_google(req: GoogleSignIn) -> dict[str, Any]:
	try:
		return accounts.sign_in(req.id_token)
	except accounts.AuthError as exc:
		raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@router.get("/auth/me")
def auth_me(authorization: str | None = Header(default=None)) -> dict[str, Any]:
	return accounts.public(_user(authorization))


@router.delete("/auth/me")
def auth_delete(authorization: str | None = Header(default=None)) -> dict[str, bool]:
	accounts.delete_account(_user(authorization))
	return {"deleted": True}


@router.get("/trips")
def get_trips(authorization: str | None = Header(default=None)) -> dict[str, Any]:
	return {"trips": accounts.trips(_user(authorization))}


@router.post("/trips")
def post_trip(trip: TripRecord, authorization: str | None = Header(default=None)) -> dict[str, Any]:
	return accounts.add_trip(_user(authorization), trip.model_dump())


def _fail(exc: strava.StravaError) -> HTTPException:
	return HTTPException(status_code=exc.status, detail=str(exc))


def _exposure(points: list[dict[str, Any]], mode: str) -> dict[str, Any]:
	net = network()
	field = current_field(net, live_service().snapshot())
	try:
		return track_exposure(net, field, points, mode)
	except ValueError as exc:
		raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/exposure/track")
def exposure_track(req: TrackRequest) -> dict[str, Any]:
	if req.mode not in {"jogger", "cyclist", "two_wheeler", "car"}:
		raise HTTPException(status_code=422, detail="unknown mode")
	return _exposure([p.model_dump() for p in req.points], req.mode)


@router.get("/integrations/strava/status")
def strava_status() -> dict[str, Any]:
	return strava.status()


@router.get("/integrations/strava/authorize")
def strava_authorize(redirect_uri: str = Query(...), mobile: bool = False) -> dict[str, str]:
	try:
		return {"url": strava.authorize_url(redirect_uri, mobile)}
	except strava.StravaError as exc:
		raise _fail(exc) from exc


@router.get("/integrations/strava/callback")
def strava_callback(code: str | None = None, scope: str | None = None, error: str | None = None) -> RedirectResponse:
	if error or not code:
		return RedirectResponse(f"/settings?strava=error&reason={error or 'no_code'}")
	try:
		strava.exchange(code, scope)
	except strava.StravaError:
		return RedirectResponse("/settings?strava=error&reason=exchange_failed")
	return RedirectResponse("/settings?strava=connected")


@router.post("/integrations/strava/exchange")
def strava_exchange(req: ExchangeRequest) -> dict[str, Any]:
	try:
		return strava.exchange(req.code, req.scope)
	except strava.StravaError as exc:
		raise _fail(exc) from exc


@router.post("/integrations/strava/disconnect")
def strava_disconnect() -> dict[str, Any]:
	return strava.disconnect()


@router.post("/integrations/strava/upload")
def strava_upload(req: UploadRequest) -> dict[str, Any]:
	try:
		return strava.upload(req.name, req.description, req.mode, [p.model_dump() for p in req.points], req.commute)
	except strava.StravaError as exc:
		raise _fail(exc) from exc


@router.get("/integrations/strava/uploads/{upload_id}")
def strava_upload_status(upload_id: int, sport_type: str | None = None) -> dict[str, Any]:
	try:
		return strava.upload_status(upload_id, sport_type)
	except strava.StravaError as exc:
		raise _fail(exc) from exc


@router.get("/integrations/strava/activities")
def strava_activities(per_page: int = 10) -> dict[str, Any]:
	try:
		return {"activities": strava.activities(per_page)}
	except strava.StravaError as exc:
		raise _fail(exc) from exc


@router.get("/integrations/strava/activities/{activity_id}/exposure")
def strava_activity_exposure(activity_id: int) -> dict[str, Any]:
	try:
		meta, points = strava.activity_track(activity_id)
	except strava.StravaError as exc:
		raise _fail(exc) from exc
	mode = strava.MODE_FOR_SPORT.get(str(meta.get("sport_type")), "jogger")
	return {"activity": meta, "exposure": _exposure(points, mode)}

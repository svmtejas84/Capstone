from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = REPO_ROOT / ".env"

# Runtime config must come from .env only; .env.example is documentation-only.
# Use override=True so stale exported shell vars do not shadow .env updates.
load_dotenv(dotenv_path=ENV_PATH, override=True)


class Settings(BaseSettings):
	model_config = SettingsConfigDict(
		extra="ignore",
		env_file=str(ENV_PATH),
		env_file_encoding="utf-8",
		env_ignore_empty=True,  # .env.example leaves BANGALORE_LAT= etc. blank
	)

	# Open-Meteo API URLs (no key required)
	open_meteo_forecast_url: str = "https://api.open-meteo.com/v1/forecast"
	open_meteo_aq_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"

	# AQICN API
	aqicn_token: str = ""
	aqicn_url: str = "https://api.waqi.info/feed/bangalore/"
	openaq_api_key: str = ""
	openaq_url: str = "https://api.openaq.org/v3"

	# Google sign-in (optional): the *Web application* OAuth client ID from Google Cloud.
	# The Android app uses the same ID (plus an Android OAuth client registered for its package + SHA-1).
	google_oauth_client_id: str = ""

	# Google Maps (optional): place search, place details and reverse geocoding for the app.
	# Enable "Places API (New)" and "Geocoding API" for the key in Google Cloud.
	google_maps_api_key: str = ""

	# Strava (optional): create an API app at https://www.strava.com/settings/api with
	# "Authorization Callback Domain" = fudgerouting (the Android app) - localhost always works for the web app.
	strava_client_id: str = ""
	strava_client_secret: str = ""

	# Bangalore coordinates
	bangalore_lat: float = 12.9716
	bangalore_lon: float = 77.5946

	# Ingestion configuration
	redis_url: str = "redis://localhost:6379"
	raw_data_dir: str = "./data/raw"
	ingestion_refresh_minutes: int = 15
	frontend_origin: str = "http://localhost:5173"

	grid_bbox: str = Field(default="12.834,77.461,13.144,77.781")

	@property
	def grid_bbox_tuple(self) -> tuple[float, float, float, float]:
		parts = [float(x.strip()) for x in self.grid_bbox.split(",")]
		if len(parts) != 4:
			raise ValueError("GRID_BBOX must contain 4 comma-separated floats")
		return (parts[0], parts[1], parts[2], parts[3])


@lru_cache(maxsize=1)
def get_settings() -> Settings:
	settings = Settings()
	# AQICN and OpenAQ are optional: without keys the app falls back to the keyless
	# Open-Meteo feeds and says so in its data-provenance panel.
	for name in ("aqicn_token", "openaq_api_key", "strava_client_id", "strava_client_secret", "google_maps_api_key", "google_oauth_client_id"):
		if getattr(settings, name) in {"your_token_here", "your_key_here", "your_client_id", "your_client_secret", "your_google_maps_key", "your_web_client_id.apps.googleusercontent.com"}:
			setattr(settings, name, "")
	return settings


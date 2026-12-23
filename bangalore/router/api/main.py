import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from router.api.dependencies import init_store
from router.api.middleware import install_middleware
from router.api.routes import router
from shared.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
	init_store(start_live=os.environ.get("TOXICITY_LIVE_DATA", "1") != "0")
	yield


def create_app() -> FastAPI:
	settings = get_settings()
	app = FastAPI(title="Bengaluru toxicity-aware navigation API", version="0.2.0", lifespan=lifespan)

	origins = {settings.frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"}
	app.add_middleware(
		CORSMiddleware,
		allow_origins=sorted(origins),
		allow_credentials=True,
		allow_methods=["*"],
		allow_headers=["*"],
	)
	app.add_middleware(GZipMiddleware, minimum_size=2048)

	install_middleware(app)
	app.include_router(router)
	# The frontend dev server proxies /api/* to this app; serve the same routes there too.
	app.include_router(router, prefix="/api")

	return app


app = create_app()

import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.routes import chat, image, vision
from app.utils.errors import setup_exception_handlers

# Configure logging format
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("callmissed-wrapper")

app = FastAPI(
    title="CallMissed API Wrapper",
    description="FastAPI production-quality wrapper backend for the CallMissed API services.",
    version="1.0.0"
)

# CORS middleware for development flexibility
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(chat.router)
app.include_router(image.router)
app.include_router(vision.router)

# Set up global exception handler mapping
setup_exception_handlers(app)

# Ensure local directories exist for static content and media uploads
os.makedirs("static/media", exist_ok=True)

# Mount the static folder to serve the frontend playground and generated media assets
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.on_event("startup")
def startup_event():
    logger.info("Initializing CallMissed Wrapper Backend...")
    try:
        settings = get_settings()
        logger.info("Configuration validated successfully.")
    except Exception as e:
        logger.critical(
            f"Configuration verification failed on startup: {str(e)}. "
            "Please ensure CALLMISSED_API_KEY environment variable is set."
        )

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "message": "CallMissed API Wrapper is running.",
        "playground_url": "/static/index.html"
    }

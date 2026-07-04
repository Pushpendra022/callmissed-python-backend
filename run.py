import sys
import uvicorn
from app.config import get_settings

if __name__ == "__main__":
    # Validate configuration on startup, showing a clear warning if .env is missing
    try:
        settings = get_settings()
    except Exception as e:
        print("\n" + "="*70)
        print(" CONFIGURATION ERROR: Environment variables are not set correctly.")
        print(f" Details: {str(e)}")
        print(" Please create a '.env' file in the root directory based on '.env.example'")
        print(" and add your CallMissed API key (prefixed with 'cm_').")
        print("="*70 + "\n")
        sys.exit(1)

    print(f"Starting FastAPI wrapper on http://{settings.host}:{settings.port}")
    print(f"Interactive Playground: http://{settings.host}:{settings.port}/static/index.html")
    print(f"Swagger API Docs: http://{settings.host}:{settings.port}/docs")
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )

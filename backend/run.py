"""
Quick start script for FreelanceFlow backend
Run this instead of uvicorn command
"""
import uvicorn
from app.core.config import settings

if __name__ == "__main__":
    print(f"🚀 Starting {settings.APP_NAME}")
    print(f"📊 Environment: {settings.ENVIRONMENT}")
    print(f"🔗 Server: http://localhost:8000")
    print(f"📚 API Docs: http://localhost:8000/docs")
    print("\n✨ Ready to accept requests!\n")

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_level="info"
    )

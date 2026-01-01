"""
Alternative entry point for the FastAPI application.
Use this file to run the server: python fastapi.py
"""
from main import app
from config import get_settings

if __name__ == "__main__":
    import uvicorn
    
    settings = get_settings()
    print("\n" + "="*50)
    print("🎬 Manim Animation API Server")
    print("="*50)
    print(f"📍 Host: {settings.host}")
    print(f"🔌 Port: {settings.port}")
    print(f"📚 Docs: http://{settings.host}:{settings.port}/docs")
    print(f"📖 ReDoc: http://{settings.host}:{settings.port}/redoc")
    print("="*50 + "\n")
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.websocket.pose_stream import router as pose_router

app = FastAPI(
    title="FORMFLOW API",
    description="AI-powered fitness coaching system",
    version="0.1.0"
)

# Allow communication with the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://formflow-ai-fitness-coach.vercel.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to FORMFLOW API",
        "status": "running"
    }


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "application": "FORMFLOW",
        "version": "0.1.0"
    }

app.include_router(pose_router)
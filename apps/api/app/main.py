from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.api.routers import missions

app = FastAPI(
    title="Green Vector Mission Control API",
    version="1.0.0",
    description="Backend API for Sustainable Flight Dispatch"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(missions.router)

class HealthResponse(BaseModel):
    status: str
    version: str

@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    return {"status": "ok", "version": "1.0.0"}

@app.get("/api/v1/system")
async def system_status():
    return {"system": "operational", "components": ["api", "db"]}

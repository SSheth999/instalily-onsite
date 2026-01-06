"""
FastAPI Main Application
=======================
REST API for serving AI insights to the React frontend.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
from dotenv import load_dotenv

from src.api.routes import contractors, insights, evaluations, search, markets

load_dotenv()

app = FastAPI(
    title="Sales Intelligence API",
    description="API for contractor sales intelligence and AI insights",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        os.getenv("FRONTEND_URL", "http://localhost:3000")
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(contractors.router, prefix="/api/contractors", tags=["contractors"])
app.include_router(insights.router, prefix="/api/insights", tags=["insights"])
app.include_router(evaluations.router, prefix="/api/evaluations", tags=["evaluations"])
app.include_router(search.router, prefix="/api/search", tags=["search"])
app.include_router(markets.router, prefix="/api/markets", tags=["markets"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Sales Intelligence API",
        "version": "1.0.0",
        "endpoints": {
            "contractors": "/api/contractors",
            "insights": "/api/insights",
            "evaluations": "/api/evaluations",
            "search": "/api/search",
            "markets": "/api/markets"
        }
    }


@app.get("/api/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)


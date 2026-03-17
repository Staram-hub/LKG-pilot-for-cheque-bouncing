"""
LKG Pilot — Cheque Bouncing Case Analysis Backend

A research-oriented, AI-powered legal judgement system for analysing
cheque bouncing cases under the Negotiable Instruments Act (India).

This is the FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.routers import get_judgement_agentic, ping_neo4j

app = FastAPI(
    title="LKG Pilot — Cheque Bouncing Case",
    description="AI-assisted legal judgement system for cheque bouncing cases (Research Use Only)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(get_judgement_agentic.router)
app.include_router(ping_neo4j.router)


@app.get("/")
def read_root() -> dict[str, str]:
    """
    Root endpoint — health check.
    """
    return {"message": "Welcome to LKG Pilot — Cheque Bouncing Case Analysis"}

# backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import router
# Remove redundant agents_router import since main frontend uses /api/chat/
from dotenv import load_dotenv
import os

app = FastAPI()

# Enable CORS for frontend (Vite runs on 5173 by default)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Explicitly load .env from backend directory
dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path)

@app.get("/")
def root():
    return {"status": "Khaadi AI backend running (agents3 agentic architecture)"}

# Register API routes
app.include_router(router, prefix="/api")

# Remove redundant agents routes - main frontend uses /api/chat/ which calls ask_agent() directly
# Only checkout endpoint is needed, which is handled through the main router

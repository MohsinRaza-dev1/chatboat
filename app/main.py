from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import engine, Base
from app.routers.auth_router import router as auth_router
from app.routers.chat_router import router as chat_router

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Chatbot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(chat_router)

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.get("/")
def root():
    return FileResponse("static/index.html")

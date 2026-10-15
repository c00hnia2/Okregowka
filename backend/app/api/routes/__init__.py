from fastapi import APIRouter

from app.api.routes import admin, health, matches, model, seasons, teams

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(teams.router)
api_router.include_router(seasons.router)
api_router.include_router(matches.router)
api_router.include_router(model.router)
api_router.include_router(admin.router)

from fastapi import APIRouter

from app.api.routes import (
    admin,
    auth,
    bets,
    health,
    matches,
    me,
    model,
    players,
    seasons,
    teams,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(teams.router)
api_router.include_router(seasons.router)
api_router.include_router(matches.router)
api_router.include_router(model.router)
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(bets.router)
api_router.include_router(players.router)
api_router.include_router(admin.router)

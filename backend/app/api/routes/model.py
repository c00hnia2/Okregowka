from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession
from app.schemas.model_version import ModelVersionOut
from app.services.predictions import get_active_version

router = APIRouter(tags=["model"])


@router.get("/model")
def get_model(db: DbSession) -> ModelVersionOut:
    version = get_active_version(db)
    if version is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "Model nie został jeszcze wytrenowany (uruchom synchronizację)",
        )
    return ModelVersionOut.model_validate(version)

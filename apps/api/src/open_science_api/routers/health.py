from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from open_science_api.database import get_session
from open_science_api.schemas import HealthRead


router = APIRouter(tags=["health"])


@router.get("/health/live", response_model=HealthRead)
def live() -> HealthRead:
    return HealthRead(status="ok")


@router.get("/health/ready", response_model=HealthRead)
def ready(session: Session = Depends(get_session)) -> HealthRead:
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database is not ready.") from None
    return HealthRead(status="ok")

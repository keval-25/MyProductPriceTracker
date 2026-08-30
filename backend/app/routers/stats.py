from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import NotificationEvent
from app.schemas import SchedulerInfo, NotificationEventOut
from app.scheduler import price_scheduler

router = APIRouter(prefix="/api/stats", tags=["Stats & Metrics"])

@router.get("/scheduler", response_model=SchedulerInfo)
def get_scheduler_info():
    info = price_scheduler.get_info()
    return SchedulerInfo(**info)

@router.get("/notifications", response_model=List[NotificationEventOut])
def get_notification_history(limit: int = 50, db: Session = Depends(get_db)):
    return (
        db.query(NotificationEvent)
        .order_by(NotificationEvent.sent_at.desc())
        .limit(limit)
        .all()
    )

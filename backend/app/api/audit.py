from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.auth import get_current_user, require_permission
from app.models import User
from app.models.audit import AuditLog
from app.schemas import PaginatedResponse
from app.schemas.audit import AuditLogOut

router = APIRouter()


@router.get("/logs", response_model=PaginatedResponse[AuditLogOut])
def list_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    resource_type: str = Query("", description="按资源类型筛选"),
    action: str = Query("", description="按操作类型筛选"),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("auditlog.view")),
):
    q = db.query(AuditLog)
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type)
    if action:
        q = q.filter(AuditLog.action == action)
    total = q.count()
    logs = q.order_by(desc(AuditLog.id)).offset((page - 1) * page_size).limit(page_size).all()
    return {"data": logs, "total": total}


def log_audit(
    db: Session,
    user: User,
    action: str,
    resource_type: str,
    resource_id: int | None = None,
    detail: str | None = None,
    ip_address: str | None = None,
) -> None:
    """写入审计日志（不提交，由调用方负责 commit）"""
    log = AuditLog(
        user_id=user.id,
        username=user.username,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail=detail,
        ip_address=ip_address,
    )
    db.add(log)

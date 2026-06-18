from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Request
from app.modules.settings.models import AuditLog

async def log_audit_action(
    db: AsyncSession, 
    request: Request,
    action: str, 
    entity: str, 
    user_id: int | None = None, 
    details: dict | None = None
):
    """
    Logs sensitive operations securely with IP address and User-Agent.
    """
    client_ip = request.client.host if request.client else None
    
    # Try to get real IP if behind proxy
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        client_ip = forwarded_for.split(",")[0]
        
    user_agent = request.headers.get("user-agent", "")[:255]
    
    audit = AuditLog(
        action=action,
        entity=entity,
        user_id=user_id,
        details=details or {},
        ip_address=client_ip,
        user_agent=user_agent
    )
    
    db.add(audit)
    await db.commit()

from collections.abc import AsyncGenerator

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config.settings import get_settings
from app.db.base import get_session
from app.models.admin_user import AdminUser

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> AdminUser:
    settings = get_settings()
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        username: str = str(payload.get("sub"))
        if username is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception

    result = await session.execute(
        select(AdminUser).where(AdminUser.username == username)
    )
    user = result.scalars().first()
    if user is None:
        raise credentials_exception
    return user


async def require_authenticated(
    current_user: AdminUser = Depends(get_current_user),
) -> AdminUser:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


async def require_admin(
    current_user: AdminUser = Depends(require_authenticated),
) -> AdminUser:
    if current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient privileges"
        )
    return current_user


async def audit_logger(
    request: Request,
    current_user: AdminUser = Depends(require_admin),
    session: AsyncSession = Depends(get_session),
) -> AsyncGenerator[AdminUser, None]:
    import time

    from app.models.audit import AuditLog

    start_time = time.monotonic()
    status_str = "success"
    try:
        yield current_user
    except Exception:
        status_str = "error"
        raise
    finally:
        latency = (time.monotonic() - start_time) * 1000
        audit = AuditLog(
            user_id=current_user.id,
            username=current_user.username,
            action=request.method,
            resource=request.url.path,
            status=status_str,
            latency_ms=latency,
            ip_address=request.client.host if request.client else None,
        )
        session.add(audit)
        await session.commit()

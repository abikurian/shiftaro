from collections.abc import Callable

from fastapi import Depends, HTTPException, status

from app.models.user import User, UserRole
from app.routers.auth import get_current_user


def require_roles(*allowed_roles: UserRole) -> Callable[[User], User]:
    """
    Create a FastAPI dependency that enforces role-based access control.

    Uses the authenticated User loaded from PostgreSQL by get_current_user()
    so permission checks always reflect the current database role rather than
    stale claims in the JWT payload.
    """
    if not allowed_roles:
        raise ValueError("require_roles() requires at least one allowed role")

    allowed_values = {role.value for role in allowed_roles}

    def _check_role(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )
        return current_user

    return _check_role

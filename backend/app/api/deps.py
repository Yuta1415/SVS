import secrets

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..core.config import settings
from ..database import get_db
from ..models.user import User

LOCAL_USERNAME = "local"
_bearer = HTTPBearer(auto_error=False)


async def require_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    x_api_token: str | None = Header(default=None, alias="X-API-Token"),
) -> None:
    """Require the configured API token when one is set.

    Empty API_TOKEN keeps the single-user localhost behaviour. Once a tunnel or
    reverse proxy exposes SVS, an unauthenticated API lets anyone delete scans
    and make this host clone repositories. The token is compared in constant
    time so a wrong guess cannot be narrowed down by response timing.
    """
    expected = settings.API_TOKEN.strip()
    if not expected:
        return

    provided = credentials.credentials if credentials else x_api_token
    if not provided or not secrets.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API token",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_local_user(db: Session = Depends(get_db)) -> User:
    """Resolve the single operator of this instance.

    Auth was removed: SVS runs on the operator's own laptop and is not exposed
    publicly, so there is nothing to authenticate against. The users table
    survives because Project.owner_id has a non-nullable FK to it, and the
    historical projects and scans are worth more than a clean schema.

    The row is deterministic: every request resolves to the same local user, so
    new projects get a stable owner and the rate limiter still has one key.
    """
    user = db.query(User).filter(User.username == LOCAL_USERNAME).first()
    if user is None:
        # A fresh database has no users at all, so the local row has to be
        # created before anything can reference it. The password is unusable
        # noise: no endpoint ever checks it.
        user = User(
            username=LOCAL_USERNAME,
            email="local@svs.local",
            hashed_password="!",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user

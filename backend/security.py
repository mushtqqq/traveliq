
import os
import secrets

from pathlib import Path
from dotenv import load_dotenv

from fastapi import Depends, HTTPException, Header
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from auth import get_current_user, get_db


load_dotenv(Path(__file__).with_name(".env"))

AUTOMATION_API_KEY = os.getenv("AUTOMATION_API_KEY")

optional_oauth2 = OAuth2PasswordBearer(
    tokenUrl="/auth/login",
    auto_error=False
)


def require_user_or_automation(
    token: str = Depends(optional_oauth2),
    x_api_key: str = Header(default=None),
    db: Session = Depends(get_db)
):
    if (
        AUTOMATION_API_KEY
        and x_api_key
        and secrets.compare_digest(
            x_api_key,
            AUTOMATION_API_KEY
        )
    ):
        return {"role": "automation"}

    if token:
        return get_current_user(token=token, db=db)

    raise HTTPException(
        status_code=401,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"}
    )

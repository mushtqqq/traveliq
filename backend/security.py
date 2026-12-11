
from fastapi import Depends
from auth import get_current_user
from models import User


def require_user_or_automation(
    user: User = Depends(get_current_user)
):
    return user

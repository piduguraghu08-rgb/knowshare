from fastapi import APIRouter, Depends

from .. import models, schemas
from ..deps import get_current_user_optional
from ..flags import flags_for_user

router = APIRouter(prefix="/flags", tags=["flags"])


@router.get("", response_model=schemas.FlagsOut)
def get_flags(user: models.User | None = Depends(get_current_user_optional)):
    return flags_for_user(user.id if user else None)

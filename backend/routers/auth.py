import logging

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.routers.deps import get_db, get_current_user
from backend.services.auth_service import AuthService, create_access_token
from backend.models.model import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserInfo,
)

router = APIRouter(prefix="/auth", tags=["认证"])
logger = logging.getLogger(__name__)
auth_service = AuthService()


@router.post("/register", response_model=TokenResponse, summary="用户注册")
def register(request: UserRegisterRequest, db: Session = Depends(get_db)):
    """
    注册新用户，注册成功后直接返回 Token（免二次登录）
    """
    try:
        user = auth_service.register(db, request.username, request.password, request.nickname)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("注册失败: %s", e)
        raise HTTPException(status_code=500, detail="注册失败，请稍后重试")

    token = create_access_token({"sub": user.sUserId})
    return TokenResponse(
        access_token=token,
        user=auth_service.to_user_info(user),
    )


@router.post("/login", response_model=TokenResponse, summary="用户登录")
def login(request: UserLoginRequest, db: Session = Depends(get_db)):
    """
    用户名密码登录，返回 JWT Token
    """
    user = auth_service.login(db, request.username, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = create_access_token({"sub": user.sUserId})
    logger.info("用户登录成功: username=%s", user.sUsername)
    return TokenResponse(
        access_token=token,
        user=auth_service.to_user_info(user),
    )


@router.get("/me", response_model=UserInfo, summary="获取当前用户信息")
def get_me(current_user: UserInfo = Depends(get_current_user)):
    """
    获取当前登录用户信息，未登录则返回临时访客信息
    """
    return current_user

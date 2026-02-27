"""
FastAPI 依赖注入模块
提供获取当前用户的依赖：
- 已登录用户：从 JWT Token 解析真实用户信息
- 未登录用户：返回临时用户（user_id 以 "guest_" 开头）
"""
import uuid
import logging
from typing import Optional

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from backend.modules.db.mysql import SessionLocal
from backend.models.model import UserInfo
from backend.services.auth_service import AuthService, decode_access_token

logger = logging.getLogger(__name__)

auth_service = AuthService()


def get_db():
    """数据库会话依赖"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> UserInfo:
    """
    获取当前用户依赖注入。

    - 请求头携带有效 Bearer Token → 返回真实用户信息
    - 未携带 Token 或 Token 无效 → 返回临时访客用户

    Returns:
        UserInfo: 当前用户信息（真实用户或临时访客）
    """
    if authorization and authorization.startswith("Bearer "):
        token = authorization[len("Bearer "):]
        payload = decode_access_token(token)
        if payload:
            user_id = payload.get("sub")
            if user_id:
                user = auth_service.get_user_by_id(db, user_id)
                if user:
                    return auth_service.to_user_info(user)

    # 未登录：生成临时访客身份（每次请求独立，前端应自行维护 session_id 来保持会话连续性）
    guest_id = f"guest_{uuid.uuid4().hex[:12]}"
    return UserInfo(
        user_id=guest_id,
        username="访客",
        nickname="访客",
        create_time=__import__("datetime").datetime.utcnow(),
    )

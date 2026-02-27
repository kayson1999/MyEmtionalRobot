import re
import uuid
import logging
import os
from datetime import datetime, timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.models.base import DBUser
from backend.models.model import UserInfo

# 帐号/密码只允许字母、数字、下划线
_SAFE_PATTERN = re.compile(r'^[A-Za-z0-9_]+$')

logger = logging.getLogger(__name__)

# JWT 配置（生产环境应从环境变量读取）
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "foru-emotional-robot-secret-key-2024")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))  # 默认7天

# 密码哈希上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """对密码进行哈希"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证密码"""
    return pwd_context.verify(plain_password, hashed_password)

 
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """生成 JWT Token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """解码 JWT Token，失败返回 None"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


class AuthService:

    def register(self, db: Session, username: str, password: str, nickname: Optional[str] = None) -> DBUser:
        """
        注册新用户

        Args:
            db: 数据库会话
            username: 帐号（唯一，只允许字母/数字/下划线）
            password: 明文密码（只允许字母/数字/下划线）
            nickname: 昵称（可选，可重复）
        Returns:
            DBUser: 新建的用户对象
        Raises:
            ValueError: 帐号已存在或格式不合法
        """
        # 帐号格式校验
        if len(username) < 3 or len(username) > 20:
            raise ValueError("帐号长度需在 3-20 位之间")
        if not _SAFE_PATTERN.match(username):
            raise ValueError("帐号只能包含字母、数字和下划线，不能含特殊字符")

        # 密码格式校验
        if len(password) < 6 or len(password) > 30:
            raise ValueError("密码长度需在 6-30 位之间")
        if not _SAFE_PATTERN.match(password):
            raise ValueError("密码只能包含字母、数字和下划线，不能含特殊字符")

        # 帐号唯一性校验
        existing = db.query(DBUser).filter(DBUser.sUsername == username).first()
        if existing:
            raise ValueError(f"帐号 '{username}' 已被注册，请换一个")

        user = DBUser(
            sUserId=str(uuid.uuid4()),
            sUsername=username,
            sPassword=hash_password(password),
            sNickname=nickname or username,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("新用户注册成功: username=%s, user_id=%s", username, user.sUserId)
        return user

    def login(self, db: Session, username: str, password: str) -> Optional[DBUser]:
        """
        用户登录验证

        Args:
            db: 数据库会话
            username: 用户名
            password: 明文密码
        Returns:
            DBUser: 验证成功的用户，失败返回 None
        """
        user = db.query(DBUser).filter(
            DBUser.sUsername == username,
            DBUser.iStatus == 1
        ).first()
        if not user:
            return None
        if not verify_password(password, user.sPassword):
            return None
        return user

    def get_user_by_id(self, db: Session, user_id: str) -> Optional[DBUser]:
        """根据 user_id 查询用户"""
        return db.query(DBUser).filter(
            DBUser.sUserId == user_id,
            DBUser.iStatus == 1
        ).first()

    def to_user_info(self, user: DBUser) -> UserInfo:
        """将 DBUser 转换为对外暴露的 UserInfo"""
        return UserInfo(
            user_id=user.sUserId,
            username=user.sUsername,
            nickname=user.sNickname,
            create_time=user.dCreateTime,
        )

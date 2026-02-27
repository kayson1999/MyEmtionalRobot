import os
import json
from urllib.parse import quote_plus
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from sqlalchemy.ext.declarative import declarative_base
import logging
from backend.models.base import (
    DBChatMessage,
    DBSession,
    EmotionAnalysis,
    DBUser,
)

logger = logging.getLogger(__name__)

# 数据库配置
# 从环境变量获取数据库URL，如果没有设置则从各个组件构建
# 注意：密码中可能含有 @、/ 等特殊字符，需要 URL 编码
_db_password = quote_plus(os.getenv('MYSQL_PASSWORD', ''))
_default_db_url = (
    f"mysql+pymysql://{os.getenv('MYSQL_USER', 'root')}:"
    f"{_db_password}@"
    f"{os.getenv('MYSQL_HOST', 'localhost')}:"
    f"{os.getenv('MYSQL_PORT', '3306')}/"
    f"{os.getenv('MYSQL_DATABASE', 'emotional_chat')}"
)
DATABASE_URL = os.getenv("DATABASE_URL", _default_db_url)

# 创建数据库引擎
engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 校验数据库连接是否成功
try:
    with engine.connect() as conn:
        logger.info("数据库连接成功！HOST: %s, DB: %s",
                    os.getenv('MYSQL_HOST', 'localhost'),
                    os.getenv('MYSQL_DATABASE', 'emotional_chat'))
except Exception as e:
    logger.error("数据库连接失败！错误信息: %s", e)

Base = declarative_base()


class DatabaseManager:
    def __init__(self):
        self.db = SessionLocal()

    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.db.close()

    def get_or_create_session(self, session_id: str, user_id: str):
        """查询会话是否存在，不存在则创建（确保会话与用户绑定）"""
        existing = (
            self.db.query(DBSession)
            .filter(DBSession.sSessionId == session_id)
            .first()
        )
        if not existing:
            session = DBSession(
                sSessionId=session_id,
                sUserId=user_id,
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            return session
        return existing

    def create_session(self, session_id, user_id):
        """创建新会话"""
        session = DBSession(
            sSessionId=session_id,
            sUserId=user_id
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def save_message(self, session_id, user_id, role, content, emotion=None, emotion_intensity=None):
        """保存聊天消息"""
        message = DBChatMessage(
            sSessionId=session_id,
            sUserId=user_id,
            sRole=role,
            sContent=content,
            sEmotion=emotion,
            fEmotionIntensity=emotion_intensity
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)
        return message

    def save_emotion_analysis(self, session_id, user_id, message_id, emotion, intensity, keywords, suggestions):
        """保存情感分析结果"""
        analysis = EmotionAnalysis(
            sSessionId=session_id,
            sUserId=user_id,
            iMessageId=message_id,
            sEmotion=emotion,
            fEmotionIntensity=intensity,
            sKeyWords=str(keywords),
            sSuggestions=str(suggestions)
        )
        self.db.add(analysis)
        self.db.commit()
        return analysis

    def update_session_title(self, session_id: str, user_id: str, title: str) -> bool:
        """
        更新会话标题，仅允许会话所有者修改

        Args:
            session_id: 会话ID
            user_id: 当前用户ID（用于鉴权）
            title: 新标题
        Returns:
            bool: 是否更新成功
        """
        session = (
            self.db.query(DBSession)
            .filter(
                DBSession.sSessionId == session_id,
                DBSession.sUserId == user_id,
                DBSession.iActive == True,
            )
            .first()
        )
        if not session:
            return False
        session.sTitle = title.strip()
        self.db.commit()
        return True

    def get_user_sessions(self, user_id: str, page: int = 1, page_size: int = 20) -> list:
        """
        查询用户的会话列表（含每个会话的消息数和最后一条消息预览）

        Args:
            user_id: 用户ID
            page: 页码（从1开始）
            page_size: 每页数量
        Returns:
            list[dict]: 会话摘要列表
        """
        offset = (page - 1) * page_size
        sessions = (
            self.db.query(DBSession)
            .filter(DBSession.sUserId == user_id, DBSession.iActive == True)
            .order_by(DBSession.dCreateTime.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        result = []
        for s in sessions:
            # 统计消息数
            msg_count = (
                self.db.query(func.count(DBChatMessage.iId))
                .filter(DBChatMessage.sSessionId == s.sSessionId)
                .scalar()
            )
            # 第一条用户消息（作为会话标题）
            first_msg = (
                self.db.query(DBChatMessage.sContent)
                .filter(
                    DBChatMessage.sSessionId == s.sSessionId,
                    DBChatMessage.sRole == "user",
                )
                .order_by(DBChatMessage.dCreateTime.asc())
                .first()
            )
            # 最后一条用户消息预览
            last_msg = (
                self.db.query(DBChatMessage.sContent)
                .filter(
                    DBChatMessage.sSessionId == s.sSessionId,
                    DBChatMessage.sRole == "user",
                )
                .order_by(DBChatMessage.dCreateTime.desc())
                .first()
            )
            # 优先使用自定义标题，否则取第一条用户消息前20字
            if s.sTitle:
                title = s.sTitle
            elif first_msg:
                raw = first_msg[0] or ''
                title = raw[:20] + ('...' if len(raw) > 20 else '')
            else:
                title = None
            
            # 查询会话的最新情绪信息（取最后一条有情绪的消息）
            latest_emotion_msg = (
                self.db.query(DBChatMessage.sEmotion, DBChatMessage.fEmotionIntensity)
                .filter(
                    DBChatMessage.sSessionId == s.sSessionId,
                    DBChatMessage.sEmotion.isnot(None),
                )
                .order_by(DBChatMessage.dCreateTime.desc())
                .first()
            )
            
            result.append({
                "session_id": s.sSessionId,
                "create_time": s.dCreateTime,
                "update_time": s.dUpdateTime or s.dCreateTime,  # 兑底处理 None
                "message_count": msg_count or 0,
                "last_message": (last_msg[0][:50] + "...") if last_msg and len(last_msg[0]) > 50 else (last_msg[0] if last_msg else None),
                "title": title,
                "emotion": latest_emotion_msg[0] if latest_emotion_msg else None,
                "emotion_intensity": latest_emotion_msg[1] if latest_emotion_msg else None,
            })
        return result

    def get_session_history(self, session_id: str, user_id: str, limit: int = 10) -> list:
        """
        查询指定会话的历史聊天记录（时间倒序，最多返回limit条）
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（用于权限验证）
            limit: 返回消息数量限制，默认10条
        Returns:
            list[dict]: 聊天消息列表
        """
        # 验证会话归属权
        session = (
            self.db.query(DBSession)
            .filter(
                DBSession.sSessionId == session_id,
                DBSession.sUserId == user_id,
                DBSession.iActive == True,
            )
            .first()
        )
        if not session:
            return []
        
        # 查询该会话的聊天记录（时间倒序，限制数量）
        messages = (
            self.db.query(DBChatMessage)
            .filter(DBChatMessage.sSessionId == session_id)
            .order_by(DBChatMessage.dCreateTime.desc())
            .limit(limit)
            .all()
        )
        
        # 转换为字典格式并返回时间正序（最新的在最后）
        result = []
        for msg in reversed(messages):
            result.append({
                "id": msg.iId,
                "session_id": msg.sSessionId,
                "user_id": msg.sUserId,
                "role": msg.sRole,
                "content": msg.sContent,
                "emotion": msg.sEmotion,
                "emotion_intensity": msg.fEmotionIntensity,
                "create_time": msg.dCreateTime,
            })
        
        return result

    def get_session_history_count(self, session_id: str, user_id: str) -> int:
        """
        查询指定会话的总消息数量
        
        Args:
            session_id: 会话ID
            user_id: 用户ID（用于权限验证）
        Returns:
            int: 消息总数
        """
        # 验证会话归属权
        session = (
            self.db.query(DBSession)
            .filter(
                DBSession.sSessionId == session_id,
                DBSession.sUserId == user_id,
                DBSession.iActive == True,
            )
            .first()
        )
        if not session:
            return 0
        
        # 统计消息数量
        count = (
            self.db.query(func.count(DBChatMessage.iId))
            .filter(DBChatMessage.sSessionId == session_id)
            .scalar()
        )
        
        return count or 0

    def get_session_history_for_context(self, session_id: str, limit: int = 10) -> list:
        """
        获取指定会话最近 N 条对话记录（user + assistant），按时间正序排列。
        供 LLM 内部构建 history 上下文使用，不做用户权限验证。

        Args:
            session_id: 会话ID
            limit: 最多返回条数，默认10
        Returns:
            list[dict]: 消息列表（时间正序，最旧的在前）
        """
        messages = (
            self.db.query(DBChatMessage)
            .filter(DBChatMessage.sSessionId == session_id)
            .order_by(DBChatMessage.dCreateTime.desc())
            .limit(limit)
            .all()
        )
        # 反转为时间正序（最旧的在前，最新的在后）
        result = []
        for msg in reversed(messages):
            result.append({
                "role": msg.sRole,
                "content": msg.sContent,
            })
        return result

    def get_recent_user_messages(self, session_id: str, limit: int = 10) -> list:
        """
        获取指定会话最近N条用户消息的内容（用于情绪分布分析）

        Args:
            session_id: 会话ID
            limit: 最多返回条数，默认10
        Returns:
            list[str]: 用户消息内容列表（时间正序）
        """
        messages = (
            self.db.query(DBChatMessage.sContent)
            .filter(
                DBChatMessage.sSessionId == session_id,
                DBChatMessage.sRole == "user",
            )
            .order_by(DBChatMessage.dCreateTime.desc())
            .limit(limit)
            .all()
        )
        # 返回时间正序（最旧的在前）
        return [m[0] for m in reversed(messages)]
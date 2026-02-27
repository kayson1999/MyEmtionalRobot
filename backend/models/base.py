from sqlalchemy import Column, Integer, BigInteger, SmallInteger, String, Text, DateTime, Float, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()


class DBUser(Base):
    """用户表"""
    __tablename__ = "tbUser"

    iId = Column(Integer, primary_key=True, autoincrement=True, index=True)
    sUserId = Column(String(100), unique=True, index=True)
    sUsername = Column(String(50), unique=True, index=True)
    sPassword = Column(String(200))  # 密码哈希
    sNickname = Column(String(100), nullable=True)
    dCreateTime = Column(DateTime, default=datetime.utcnow)
    dUpdateTime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    iStatus = Column(SmallInteger, default=1)  # 用户状态：1-正常，0-禁用


class DBSession(Base):
    """聊天会话表"""
    __tablename__ = "tbChatSession"

    iId = Column(Integer, primary_key=True, autoincrement=True, index=True)
    sSessionId = Column(String(100), unique=True, index=True)
    sUserId = Column(String(100), index=True)
    sTitle = Column(String(100), nullable=True, default=None)  # 会话自定义标题
    dCreateTime = Column(DateTime, default=datetime.utcnow)
    dUpdateTime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    iActive = Column(Boolean, default=True)

class DBChatMessage(Base):
    """聊天消息表"""
    __tablename__ = "tbChatMessage"
    
    iId = Column(Integer, primary_key=True, autoincrement=True, index=True)
    sSessionId = Column(String(100), index=True)
    sUserId = Column(String(100), index=True)
    sRole = Column(String(20))  # 角色：user, assistant, system
    sContent = Column(Text)
    sEmotion = Column(String(50))  # 情感标签
    fEmotionIntensity = Column(Float)  # 情感强度
    dCreateTime = Column(DateTime, default=datetime.utcnow)

class EmotionAnalysis(Base):
    """情感分析记录表"""
    __tablename__ = "tbEmotionAnalysis"
    
    iId = Column(Integer, primary_key=True, autoincrement=True, index=True)
    sSessionId = Column(String(100), index=True)
    sUserId = Column(String(100), index=True)
    iMessageId = Column(BigInteger)  # 关联到chat_messages.id
    sEmotion = Column(String(50))
    fEmotionIntensity = Column(Float)
    sKeyWords = Column(Text)  # JSON格式存储关键词
    sSuggestions = Column(Text)  # JSON格式存储建议
    dCreateTime = Column(DateTime, default=datetime.utcnow)
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime

# ===== 聊天相关模型 =====

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    deep_thinking: Optional[bool] = False  # 深度思考模式

class ChatResponse(BaseModel):
    response: str
    session_id: str
    emotion: Optional[str] = None
    emotion_intensity: Optional[float] = None
    emotion_distribution: Optional[Dict[str, float]] = None  # 多情绪比例分布 {emotion: ratio}
    suggestions: Optional[List[str]] = None
    timestamp: datetime = Field(default_factory=datetime.now)
    context: Optional[Dict[str, Any]] = None
    plugin_used: Optional[str] = None  # 使用的插件名称
    plugin_result: Optional[Dict[str, Any]] = None  # 插件调用结果

class ChatMessage(BaseModel):
    """聊天消息模型"""
    id: int
    session_id: str
    user_id: str
    role: str  # user, assistant, system
    content: str
    emotion: Optional[str] = None
    emotion_intensity: Optional[float] = None
    create_time: datetime

class ChatHistoryResponse(BaseModel):
    """历史聊天记录响应"""
    session_id: str
    messages: List[ChatMessage]
    total_count: int
    title: Optional[str] = None


# ===== 认证相关模型 =====

class UserRegisterRequest(BaseModel):
    """用户注册请求"""
    username: str
    password: str
    nickname: Optional[str] = None

class UserLoginRequest(BaseModel):
    """用户登录请求"""
    username: str
    password: str

class UserInfo(BaseModel):
    """用户信息（对外暴露，不含密码）"""
    user_id: str
    username: str
    nickname: Optional[str] = None
    create_time: datetime

class TokenResponse(BaseModel):
    """登录成功返回的 Token"""
    access_token: str
    token_type: str = "bearer"
    user: UserInfo

class SessionSummary(BaseModel):
    """会话摘要"""
    session_id: str
    create_time: datetime
    update_time: Optional[datetime] = None  # 首次插入时可能为 None
    message_count: int
    last_message: Optional[str] = None  # 最后一条消息预览（最多50字）
    title: Optional[str] = None          # 会话标题（取第一条用户消息前20字）

class UpdateSessionTitleRequest(BaseModel):
    """修改会话标题请求"""
    title: str = Field(..., min_length=1, max_length=100, description="新的会话标题")
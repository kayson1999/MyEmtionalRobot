
import logging
from typing import List

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from backend.routers.deps import get_current_user, get_db
from backend.services.chat_service import ChatService
from backend.models.model import ChatRequest, ChatResponse, UserInfo, SessionSummary, UpdateSessionTitleRequest, ChatHistoryResponse
from backend.modules.db.mysql import DatabaseManager

router = APIRouter(prefix="/chat", tags=["聊天"])

logger = logging.getLogger(__name__)

# 初始化服务
chat_service = ChatService()


@router.post("/simple", response_model=ChatResponse)
async def chat_simple(
    request: ChatRequest,
    current_user: UserInfo = Depends(get_current_user),
):
    """
    简单聊天接口（不使用插件）。
    已登录用户使用真实 user_id，未登录用户使用临时 guest_id。
    """
    try:
        # 将登录态的 user_id 注入请求（前端传入的 user_id 以登录态为准）
        request.user_id = current_user.user_id
        response = await chat_service.chat(request, use_plugin=False)
        return response
    except Exception as e:
        logger.error("简单聊天接口错误: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}/history", response_model=ChatHistoryResponse, summary="查询会话历史记录")
def get_session_history(
    session_id: str,
    current_user: UserInfo = Depends(get_current_user),
):
    """
    查询指定会话的历史聊天记录，返回最近的10条消息（时间倒序）
    
    注意：只有会话所有者才能查看自己的聊天记录
    """
    # 访客用户无法查看历史记录
    if current_user.user_id.startswith("guest_"):
        raise HTTPException(status_code=403, detail="访客用户无法查看历史聊天记录")
    
    try:
        with DatabaseManager() as db_manager:
            # 查询历史记录（默认返回最近的10条）
            messages = db_manager.get_session_history(
                session_id=session_id,
                user_id=current_user.user_id,
                limit=10
            )
            # 查询总消息数
            total_count = db_manager.get_session_history_count(
                session_id=session_id,
                user_id=current_user.user_id
            )
        
        # 获取会话标题
        session_title = None
        if messages:
            with DatabaseManager() as db_manager:
                session = db_manager.get_or_create_session(session_id, current_user.user_id)
                session_title = session.sTitle if session else None
        
        return ChatHistoryResponse(
            session_id=session_id,
            messages=messages,
            total_count=total_count,
            title=session_title
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error("查询会话历史记录失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/sessions/{session_id}/title", summary="修改会话标题")
def update_session_title(
    session_id: str,
    body: UpdateSessionTitleRequest,
    current_user: UserInfo = Depends(get_current_user),
):
    """
    修改指定会话的标题，仅会话所有者可操作。
    """
    if current_user.user_id.startswith("guest_"):
        raise HTTPException(status_code=403, detail="访客用户无法修改会话标题")
    try:
        with DatabaseManager() as db_manager:
            ok = db_manager.update_session_title(
                session_id=session_id,
                user_id=current_user.user_id,
                title=body.title,
            )
        if not ok:
            raise HTTPException(status_code=404, detail="会话不存在或无权限修改")
        return {"success": True, "session_id": session_id, "title": body.title}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("修改会话标题失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions", response_model=List[SessionSummary], summary="查询我的会话列表")
def get_my_sessions(
    page: int = 1,
    page_size: int = 20,
    current_user: UserInfo = Depends(get_current_user),
):
    """
    查询当前登录用户的历史会话列表。
    未登录（访客）用户返回空列表。
    """
    # 访客用户没有持久化会话
    if current_user.user_id.startswith("guest_"):
        return []

    try:
        with DatabaseManager() as db_manager:
            sessions = db_manager.get_user_sessions(
                user_id=current_user.user_id,
                page=page,
                page_size=page_size,
            )
        return [SessionSummary(**s) for s in sessions]
    except Exception as e:
        logger.error("查询会话列表失败: %s", e)
        raise HTTPException(status_code=500, detail=str(e))
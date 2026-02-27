# 聊天逻辑层，处理所有聊天逻辑

import uuid

from typing import Dict, Optional, Any, List
from backend.models.model import ChatRequest, ChatResponse
from backend.modules.vector.chroma import ChromaMemoryManager
from backend.modules.llm.core.llm_core_simply import SimpleEmotionalChatEngine

# 带插件引擎

# 导入RAG服务

# 导入意图识别服务

# 导入增强版输入处理器


class ChatService:

    def __init__(
        self,
        memory_service = None,
        context_service = None,
        use_rag: bool = True,
        use_intent: bool = True,
        use_enhanced_processor: bool = True,
    ):
        """
        初始化聊天服务

        Args:
            memory_service: 记忆服务
            context_service: 上下文服务
            use_rag: 是否使用RAG
            use_intent: 是否使用意图识别
            use_enhanced_processor: 是否启用增强版输入处理器
        """
        # 使用引擎
        self.simply_engine = SimpleEmotionalChatEngine()

    async def chat(self, request: ChatRequest, use_plugin: bool = True) -> ChatResponse:
        """
        处理聊天请求

        Args:
            request: 聊天请求对象
            use_plugin: 是否使用插件
        Returns:
            ChatResponse: 聊天响应对象
        """
        
        if not request.session_id:
            # 生成新的session_id
            request.session_id = str(uuid.uuid4())
        if use_plugin:
            raise NotImplementedError("插件模式尚未实现")
        else:
            return self.simply_engine.chat(request)

    def _chat_with_memory(self, request: ChatRequest) -> ChatResponse:
        """
        使用记忆系统处理聊天请求

        Args:
            request: 聊天请求对象
        Returns:
            ChatResponse: 聊天响应对象
        """
        raise NotImplementedError("_chat_with_memory 尚未实现")
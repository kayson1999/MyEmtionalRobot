# 简化版LangChain聊天引擎

import logging
import uuid

from config import Config
from backend.models.model import ChatRequest, ChatResponse
from backend.modules.db.mysql import DatabaseManager
from backend.prompts.prompt import (
    build_full_prompt,
    get_conversation_template,
    FORU_SYSTEM_PROMPT,
)

logger = logging.getLogger(__name__)

# 导入 LangChain
try:
    
    from langchain_openai import ChatOpenAI
    from langchain_core.prompts import ChatPromptTemplate
    from langchain_core.output_parsers import StrOutputParser

    AVAILABLE_LANGCHAIN = True
except ImportError:
    AVAILABLE_LANGCHAIN = False
    ChatOpenAI = None
    ChatPromptTemplate = None
    StrOutputParser = None
    logger.info("LangChain is not available, use http")


# 导入向量数据库
try:
    from backend.modules.vector.chroma import ChromaMemoryManager

    AVAILABLE_VECTOR_STORE = True
except ImportError as e:
    AVAILABLE_VECTOR_STORE = False
    logger.warning("Vector store is not available: %s", e)


class SimpleEmotionalChatEngine:
    def __init__(self):
        # 初始化API配置 - 使用统一LLM配置
        self.api_key = Config.LLM_API_KEY
        self.api_base_url = Config.LLM_API_BASE_URL
        self.model = Config.LLM_MODEL

        if not self.api_key:
            logger.warning("API_KEY not set, fallback model")
            self.api_key = None

        # step1 初始化向量数据库
        if AVAILABLE_VECTOR_STORE:
            try:
                self.vector_store = ChromaMemoryManager()
                logger.info("Vector store initialized")
            except Exception as e:
                logger.warning("Failed to initialize vector store: %s", e)
                self.vector_store = None
        else:
            self.vector_store = None
            logger.warning("Vector store is not available")

        # step2 初始化LangChain组件（LCEL表达式）
        if AVAILABLE_LANGCHAIN:
            try:
                # step2.1 初始化LLM模型
                self.llm = ChatOpenAI(
                    temperature=Config.LANGCHAIN_TEMPERATURE,
                    api_key=self.api_key,
                    base_url=self.api_base_url,
                    model_name=self.model,
                )
                logger.info("LangChain initialized")

                # step2.2 Prompt模版（指令），定义AI人格和行为准则
                self.template = get_conversation_template().format(
                    system_prompt=FORU_SYSTEM_PROMPT
                )

                # step2.3 创建提示模版和链（LCEL表达式）
                self.prompt = ChatPromptTemplate.from_template(self.template)
                self.output_parser = StrOutputParser()
                # 构建链：chain = prompt | model | output_parser
                self.chain = self.prompt | self.llm | self.output_parser
                logger.info("LangChain chain initialized")
            except Exception as e:
                logger.warning("Failed to initialize LangChain: %s", e)
                self.llm = None
                self.chain = None
        else:
            self.llm = None
            self.chain = None
            logger.warning("LangChain is not available")

        # step3 情感关键词映射
        self.emotion_keywords = Config.SYSTEM_EMOTION_KEYWORDS

    def analyze_emotion(self, user_input: str) -> str:
        """分析用户输入中的情绪，并提出建议"""
        input_lower = user_input.lower()

        emotion_scores = {}
        for emotion, keywords in self.emotion_keywords.items():
            score = sum(1 for keyword in keywords if keyword in input_lower)
            if score > 0:
                emotion_scores[emotion] = score

        if emotion_scores:
            dominant_emotion = max(emotion_scores, key=emotion_scores.get)
            intensity = min(emotion_scores[dominant_emotion] * 2, 10)
        else:
            dominant_emotion = "neutral"
            intensity = 5

        suggestions = self._get_emotion_suggestions(dominant_emotion)

        return {
            "emotion": dominant_emotion,
            "intensity": intensity,
            "keywords": self.emotion_keywords.get(dominant_emotion, []),
            "suggestions": suggestions,
        }

    def analyze_emotion_distribution(self, messages: list) -> dict:
        """分析多条用户消息的情绪分布，返回各情绪占比（0~1）"""
        # 统计每条消息的主导情绪
        emotion_counts = {}
        total = 0
        for msg in messages:
            input_lower = msg.lower()
            emotion_scores = {}
            for emotion, keywords in self.emotion_keywords.items():
                score = sum(1 for keyword in keywords if keyword in input_lower)
                if score > 0:
                    emotion_scores[emotion] = score
            if emotion_scores:
                dominant = max(emotion_scores, key=emotion_scores.get)
            else:
                dominant = "neutral"
            emotion_counts[dominant] = emotion_counts.get(dominant, 0) + 1
            total += 1

        if total == 0:
            return {"neutral": 1.0}

        # 转换为比例，只保留比例 > 0 的情绪，按比例降序排列
        distribution = {e: round(c / total, 4) for e, c in emotion_counts.items()}
        distribution = dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))
        return distribution

    def _get_emotion_suggestions(self, emotion):
        """根据情感类型获取建议"""
        suggestions_map = Config.SYSTEM_SUGGESTION_MAP
        return suggestions_map.get(emotion, suggestions_map["neutral"])

    def generate_response(self, user_input, user_id, session_id):

        # step1. 安全检查

        # step2. 上下文构建：短期记忆（按时间顺序）、长期记忆（语义检索）
        recent_context = ""
        long_term_context = ""

        # step2.1 从 MySQL 按时间顺序读取最近对话历史（短期记忆）
        # 注意：当前用户消息已提前存入DB，需排除最后一条避免重复
        try:
            with DatabaseManager() as db_manager:
                recent_msgs = db_manager.get_session_history_for_context(
                    session_id=session_id, limit=11
                )
                # 排除最后一条（即当前用户刚发送的消息，已在 input 中传入）
                if recent_msgs and recent_msgs[-1]["role"] == "user":
                    recent_msgs = recent_msgs[:-1]
                if recent_msgs:
                    lines = []
                    for msg in recent_msgs:
                        role_label = "用户" if msg["role"] == "user" else "ForU情感助手"
                        lines.append(f"{role_label}：{msg['content']}")
                    recent_context = "\n".join(lines)
        except Exception as e:
            logger.error("Failed to retrieve recent context from DB: %s", e)

        # step2.2 从向量数据库检索语义相关的长期记忆
        if self.vector_store:
            try:
                memorys = self.vector_store.retrieve_memories(
                    session_id=session_id, query=user_input
                )
                if memorys:
                    for memory in memorys:
                        if "documents" in memory and memory["documents"]:
                            long_term_context += memory["documents"] + "\n"
            except Exception as e:
                logger.error("Failed to retrieve memories: %s", e)

        # step3. 优先使用LCEL链
        if self.chain:
            try:
                # 4. 使用链生成回应 (chain.invoke) - 包含长期记忆
                history_text = recent_context.strip() if recent_context.strip() else "（这是新对话的开始）"
                response = self.chain.invoke(
                    {
                        "memory": long_term_context,
                        "history": history_text,
                        "input": user_input,
                    }
                )
                return response
            except Exception as e:
                logger.error("LangChain error ({}): {}".format(self.model, e))

        # 使用传统 HTTP 请求方式（兼容模式）
        return self._call_api_traditional(user_input, recent_context, long_term_context)

    def chat(self, request: ChatRequest) -> ChatResponse:
        """处理聊天请求"""
        session_id = request.session_id or str(uuid.uuid4())
        user_id = request.user_id or "anonymous"

        logger.debug("simplyChat request session_id: %s, user_id: %s", session_id, user_id)

        # step1. 情感分析（单条消息）
        emotion_data = self.analyze_emotion(request.message)
        # step2. 用户数据存储
        with DatabaseManager() as db_manager:
            # 保存会话（如果不存在则创建，确保会话与用户绑定）
            db_manager.get_or_create_session(session_id=session_id, user_id=user_id)
            # 保存用户输入信息
            user_message = db_manager.save_message(
                session_id=session_id,
                user_id=user_id,
                role="user",
                content=request.message,
                emotion=emotion_data["emotion"],
                emotion_intensity=emotion_data["intensity"],
            )
            # 保存情感分析结果
            db_manager.save_emotion_analysis(
                session_id=session_id,
                user_id=user_id,
                message_id=user_message.iId,
                emotion=emotion_data["emotion"],
                intensity=emotion_data["intensity"],
                keywords=emotion_data["keywords"],
                suggestions=emotion_data["suggestions"],
            )

        # step3. 生成响应 并存入数据库
        response_text = self.generate_response(
            user_input=request.message, user_id=user_id, session_id=session_id
        )
        with DatabaseManager() as db_manager:
            db_manager.save_message(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=response_text,
                emotion=emotion_data.get("emotion", "neutral"),
                emotion_intensity=emotion_data["intensity"],
            )

        # step4 向量数据库存储（长期记忆） - 包含用户输入和AI回应
        if self.vector_store:
            try:
                self.vector_store.add_conversation({
                    "session_id": session_id,
                    "request": request.message,
                    "response": response_text,
                    "emotion": emotion_data["emotion"],
                })
            except Exception as e:
                logger.error("Failed to add conversation to vector store: %s", e)
        
        # step5. 计算最近消息的情绪分布（取最近10条用户消息）
        emotion_distribution = {}
        try:
            with DatabaseManager() as db_manager:
                recent_msgs = db_manager.get_recent_user_messages(session_id=session_id, limit=10)
                if recent_msgs:
                    emotion_distribution = self.analyze_emotion_distribution(recent_msgs)
        except Exception as e:
            logger.warning("Failed to get recent messages for emotion distribution: %s", e)
            emotion_distribution = {emotion_data["emotion"]: 1.0}

        # step6. 返回响应
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            emotion=emotion_data["emotion"],
            suggestions=emotion_data["suggestions"][:3],
            emotion_distribution=emotion_distribution,
        )

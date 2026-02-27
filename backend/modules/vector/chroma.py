from typing import List, Dict, Any, Optional

import chromadb
from chromadb.config import Settings
import os
import time
from config import Config
import logging
import uuid
import shutil

logger = logging.getLogger(__name__)


class ChromaMemoryManager:
    def __init__(self):
        settings = Settings(anonymized_telemetry=False, allow_reset=True)

        db_path = Config.CHROMA_PERSIST_PATH

        # 使用工厂方法创建健康的客户端
        self.client = self._create_healthy_client(db_path, settings)
        self.embedder = None

        # 初始化集合
        self._initialize_collections()

    def _create_healthy_client(
        self, db_path: str, settings: Settings, max_attempts: int = 2
    ):
        """创建健康的ChromaDB客户端，自动处理损坏的数据库"""
        for attempt in range(max_attempts):
            try:
                client = chromadb.PersistentClient(
                    path=db_path, settings=settings
                )  # 本地持久化存储

                # 健康检查
                client.list_collections()

                logger.info("ChromaDB client init success")
                return client

            except Exception as e:
                logger.error(
                    "ChromaDB init failed (attempt %d/%d): %s", attempt + 1, max_attempts, e
                )

                if attempt < max_attempts - 1:
                    # 删除损坏的数据库
                    if os.path.exists(db_path):
                        try:
                            shutil.rmtree(db_path)
                            logger.info("ChromaDB clean db: %s", db_path)
                        except Exception as rm_error:
                            logger.error("ChromaDB clean db failed: %s", rm_error)
                            raise
                else:
                    # 最后一次尝试失败，抛出异常
                    raise RuntimeError(f"cannot create healthy ChromaDB client: {e}")

    def _initialize_collections(self):
        """初始化ChromaDB所有集合"""
        from chromadb.utils import embedding_functions

        default_ef = embedding_functions.DefaultEmbeddingFunction()  # 默认Embedding函数

        collections_config = [
            ("conversations", "对话记录"),
            ("knowledges", "知识库"),
            ("emotions", "情感模式"),
        ]

        for name, description in collections_config:
            try:
                collection = self.client.get_or_create_collection(
                    name=name,
                    embedding_function=default_ef,
                    metadata={"hnsw:space": "cosine"},
                )
                setattr(self, f"{name}_collection", collection)
                logger.info("ChromaDB collection '%s' (%s) init success", name, description)
            except Exception as e:
                logger.error("ChromaDB collection create '%s' failed: %s", name, e)
                raise

    def add_conversation(self, conversation: Dict[str, Any]):
        """存储对话记录"""
        required_fields = ["session_id", "request", "response"]
        for field in required_fields:
            if field not in conversation:
                raise ValueError(f"add conversation lack: {field}")

        doc_id = f"{conversation['session_id']}_{uuid.uuid4().hex[:8]}"
        emotion = conversation.get("emotion") or "neutral"
        conversation_text = f"User: {conversation['request']}\\ForU: {conversation['response']}\nEmotion: {emotion}\n"

        self.conversations_collection.add(
            ids=[doc_id],
            documents=[conversation_text],
            metadatas=[
                {
                    "session_id": conversation["session_id"],
                    "emotion": emotion,
                    "timestamp": str(int(time.time())),
                }
            ],
        )

    def query_similar_conversations(self, query: str, session_id: str = None, top_k: int = 5):
        """查询相似对话"""
        results = self.conversations_collection.query(
            query_texts=[query],
            n_results=top_k,
            where={"session_id": session_id} if session_id else None,
        )
        return results

    def query_session_history(self, session_id: str, top_k: int = 10):
        """查询会话历史"""
        results = self.conversations_collection.query(
            where={"session_id": session_id},
            n_results=top_k,
        )
        return results

    def retrieve_memories(self, session_id: str, query: str, top_k: int = 5):
        """检索相关记忆"""
        results = self.conversations_collection.query(
            query_texts=[query],
            where={"session_id": session_id},
            n_results=top_k,
        )
        
        # 提取记忆
        memories = []
        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                memory = {
                    'id': results['ids'][0][i],
                    'documents': doc,
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i] if 'distances' in results else None
                }
                memories.append(memory)
        logger.debug("retrieve memories: %s, session_id: %s, query: %s", memories, session_id, query)
        return memories 

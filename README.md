# ForU 情感机器人 v1

> 一款基于大语言模型（LLM）的情感陪伴聊天机器人，支持情感识别、多会话管理、用户认证及长期记忆。

---

## 目录

- [项目简介](#项目简介)
- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [快速开始](#快速开始)
- [环境变量配置](#环境变量配置)
- [数据库初始化](#数据库初始化)
- [API 接口](#api-接口)

---

## 项目简介

ForU 是一个情感陪伴型聊天机器人，能够识别用户的情绪状态（开心、悲伤、焦虑、愤怒等），并给出有针对性的情感回应和建议。支持用户注册登录、多会话管理、云端历史同步，以及基于向量数据库的长期记忆能力。

- v1.0 支持会话持久化的简单问答，接入记忆能力，通过关键词识别用户情绪。

---

## 功能特性

- **情感识别**：自动分析用户输入中的情绪类型（支持 9 种情感分类），并给出情感强度评分和建议
- **智能对话**：基于 LangChain + OpenAI 兼容接口（支持阿里云通义千问等）的对话引擎，含长期记忆上下文
- **用户认证**：JWT 登录/注册，账号唯一，密码 bcrypt 加密，支持访客临时会话
- **多会话管理**：
  - 登录用户可创建多个会话，会话与用户身份绑定
  - 支持修改会话标题并同步云端
  - 登录后自动拉取历史会话列表
  - 未登录用户使用临时会话（不持久化）
- **长期记忆**：基于 ChromaDB 向量数据库，跨会话检索相关历史对话
- **前端界面**：纯原生 HTML/CSS/JS，无需构建工具，开箱即用

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | FastAPI + Uvicorn |
| LLM 引擎 | LangChain + OpenAI 兼容接口（通义千问 / GPT 等） |
| 向量数据库 | ChromaDB + Sentence Transformers |
| 关系数据库 | MySQL 8.0+ （PyMySQL + SQLAlchemy 1.x） |
| 认证 | JWT（python-jose） + bcrypt |
| 前端 | 原生 HTML5 / CSS3 / JavaScript（无框架） |

---

## 项目结构

```
emotional_robot/
├── main.py                  # 整合启动器（后端API + 前端静态服务器）
├── config.py                # 全局配置（情感关键词、建议语等）
├── config.env               # 环境变量（需自行创建，参考下方说明）
├── requirements.txt         # Python 依赖
├── backend/
│   ├── db.sql               # 数据库建表 SQL
│   ├── models/
│   │   ├── base.py          # SQLAlchemy ORM 模型
│   │   └── model.py         # Pydantic 请求/响应模型
│   ├── modules/
│   │   ├── db/
│   │   │   └── mysql.py     # 数据库操作封装（DatabaseManager）
│   │   ├── llm/
│   │   │   └── core/
│   │   │       └── llm_core_simply.py  # LLM 对话引擎（LangChain LCEL）
│   │   ├── vector/
│   │   │   └── chroma.py    # ChromaDB 向量记忆管理
│   │   ├── intent/          # 意图识别模块（预留）
│   │   └── rag/             # RAG 检索增强模块（预留）
│   ├── prompts/
│   │   └── prompt.py        # 系统 Prompt 模板
│   ├── routers/
│   │   ├── auth.py          # 认证路由（注册/登录/获取用户信息）
│   │   ├── chat.py          # 聊天路由（发送消息/会话管理）
│   │   └── deps.py          # 依赖注入（JWT 解析、DB Session）
│   └── services/
│       ├── auth_service.py  # 用户认证业务逻辑
│       └── chat_service.py  # 聊天业务逻辑
└── frontend/
    ├── index.html           # 前端主页面
    ├── app.js               # 前端逻辑（会话管理、API 调用）
    └── style.css            # 样式
```

---

## 快速开始

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd emotional_robot
```

### 2. 安装依赖

推荐使用 Python 3.10 或 3.11。

```bash
pip install -r requirements.txt
```

> 如果网络较慢，可使用阿里云镜像：
> ```bash
> pip install -r requirements.txt -i http://mirrors.cloud.aliyuncs.com/pypi/simple --trusted-host mirrors.cloud.aliyuncs.com
> ```

### 3. 配置环境变量

在项目根目录创建 `config.env` 文件（参考 [环境变量配置](#环境变量配置)）。

### 4. 初始化数据库

```bash
mysql -u root -p < backend/db.sql
```

### 5. 启动服务（整合启动）

#### 同时启动后端和前端服务（推荐）
```bash
python main.py --both
```
- 后端服务运行在 `http://0.0.0.0:8000`，提供API接口
- 前端服务运行在 `http://localhost:3000`，提供用户界面

#### 仅启动后端API服务
```bash
python main.py --backend
```
后端服务运行在 `http://0.0.0.0:8000`，提供API接口。

#### 仅启动前端静态服务器
```bash
python main.py --frontend
```
前端服务运行在 `http://localhost:3000`，提供用户界面。

#### 默认启动方式（等同于--both）
```bash
python main.py
```
同时启动后端和前端服务。

### 6. 访问应用

在浏览器中访问 `http://localhost:3000` 即可使用完整的前后端应用。

---

## 环境变量配置

在项目根目录创建 `config.env` 文件，内容如下：

```env
# LLM 配置（支持 OpenAI 兼容接口，如阿里云通义千问）
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DEFAULT_MODEL=qwen-plus

# 数据库配置
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_db_password
DB_NAME=emotional_robot

# JWT 配置
JWT_SECRET_KEY=your_jwt_secret_key_here
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=10080

# ChromaDB 向量数据库存储路径
CHROMA_PERSIST_DIRECTORY=./chroma_db

# LangChain 温度参数（0.0 ~ 1.0，越低越稳定）
LANGCHAIN_TEMPERATURE=0.1
```

---

## 数据库初始化

执行 `backend/db.sql` 创建以下数据表：

| 表名 | 说明 |
|------|------|
| `tbUser` | 用户表（账号、密码哈希、昵称） |
| `tbChatSession` | 聊天会话表（会话ID、用户绑定、标题） |
| `tbChatMessage` | 聊天消息表（消息内容、情感标签） |
| `tbEmotionAnalysis` | 情感分析记录表（情感类型、强度、关键词、建议） |

---

## API 接口

后端服务启动后可访问 `http://localhost:8000/docs` 查看完整 Swagger 文档。

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/auth/register` | 用户注册，返回 JWT Token |
| POST | `/auth/login` | 用户登录，返回 JWT Token |
| GET  | `/auth/me` | 获取当前用户信息（支持访客） |

### 聊天

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/chat/simple` | 发送消息，返回 AI 回复及情感分析 |
| GET  | `/chat/sessions` | 获取当前用户的历史会话列表 |
| GET  | `/chat/sessions/{session_id}/history` | 查询指定会话的历史聊天记录（最近10条） |
| PUT  | `/chat/sessions/{session_id}/title` | 修改会话标题 |

### 请求示例

**发送消息**
```json
POST /chat/simple
{
  "message": "今天心情很差，感觉很沮丧",
  "session_id": "your-session-uuid"
}
```

**响应**
```json
{
  "response": "我理解你现在的心情，每个人都会有难过的时刻...",
  "session_id": "your-session-uuid",
  "emotion": "sad",
  "suggestions": ["可以告诉我发生了什么吗？", "..."]
}
```

---

## 注意事项

- `pysqlite3-binary` 用于解决 ChromaDB 对 SQLite 版本的要求，仅在 Linux/macOS 上有效，Windows 用户可跳过
- LangChain 版本锁定在 `0.2.x` 以兼容 Pydantic v1，如需升级请同步升级 Pydantic 至 v2
- 访客用户的会话数据不持久化，刷新页面后会话消失
- **整合启动**：后端API服务（端口8000）和前端静态服务（端口3000）可通过单一命令启动，支持多种启动模式（--both、--backend、--frontend）
- 前端页面需要配置正确的后端API地址，默认已配置为 `http://localhost:8000`

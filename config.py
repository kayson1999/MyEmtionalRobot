import os
from pathlib import Path
from dotenv import load_dotenv

# 加载.env配置文件
env_path = Path(__file__).parent / "config.env"
load_dotenv(env_path)

# 获取项目根目录
PROJECT_ROOT = os.getenv("PROJECT_ROOT", str(Path(__file__).parent))


class Config:

    # LLM 配置
    LLM_API_KEY = (
        os.getenv("LLM_API_KEY")
        or os.getenv("DASHSCOPE_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )
    LLM_API_BASE_URL = os.getenv("LLM_BASE_URL") or os.getenv(
        "API_BASE_URL", "https://api.openai.com/v1"
    )
    LLM_MODEL = os.getenv("DEFAULT_MODEL", "qwen-plus")

    # Chroma 配置
    CHROMA_PERSIST_PATH = os.getenv(
        "CHROMA_PERSIST_DIRECTORY", os.path.join(PROJECT_ROOT, "chroma_db")
    )

    # LangChain 配置
    LANGCHAIN_TEMPERATURE = float(os.getenv("LANGCHAIN_TEMPERATURE", 0.1))

    # ForU 系统配置
    SYSTEM_EMOTION_KEYWORDS = {
        "happy": ["开心", "高兴", "快乐", "兴奋", "满意", "幸福", "😊", "😄", "🎉"],
        "sad": ["难过", "伤心", "沮丧", "失落", "痛苦", "抑郁", "😢", "😭", "💔"],
        "angry": ["愤怒", "生气", "恼火", "愤怒", "暴躁", "😠", "😡", "🔥"],
        "anxious": ["焦虑", "担心", "紧张", "不安", "恐惧", "😰", "😨", "😟"],
        "excited": ["兴奋", "激动", "期待", "迫不及待", "兴奋", "🎊", "✨", "🚀"],
        "confused": ["困惑", "迷茫", "不明白", "不懂", "疑惑", "😕", "🤔", "❓"],
        "frustrated": ["沮丧", "挫败", "失望", "无奈", "😤", "😩", "😒"],
        "lonely": ["孤独", "寂寞", "孤单", "😔", "😞", "💭"],
        "grateful": ["感谢", "感激", "谢谢", "🙏", "💝", "❤️"],
    }
    SYSTEM_SUGGESTION_MAP = {
        "happy": [
            "很高兴看到你这么开心！有什么特别的事情想要分享吗？",
            "你的快乐感染了我！让我们一起保持这种积极的状态吧！",
            "太棒了！有什么秘诀让心情保持这么好的吗？",
        ],
        "sad": [
            "我理解你现在的心情，每个人都会有难过的时刻。",
            "可以告诉我发生了什么吗？我愿意倾听。",
            "虽然现在很难过，但这些感受都是正常的，你并不孤单。",
        ],
        "angry": [
            "我能感受到你的愤怒，让我们先深呼吸一下。",
            "是什么事情让你感到愤怒？我们可以一起分析一下。",
            "愤怒是正常的情绪，重要的是如何表达和处理它。",
        ],
        "anxious": [
            "焦虑确实让人感到不安，让我们一起面对它。",
            "可以告诉我你在担心什么吗？有时候说出来会好很多。",
            "深呼吸，我们可以一步一步来解决你担心的问题。",
        ],
        "excited": [
            "你的兴奋很有感染力！有什么好事要发生了吗？",
            "兴奋的感觉真棒！让我们一起期待美好的事情！",
            "看到你这么兴奋，我也跟着开心起来了！",
        ],
        "confused": [
            "困惑是学习过程中的正常现象，我们一起理清思路。",
            "可以具体告诉我哪里让你感到困惑吗？",
            "慢慢来，我们可以一步步分析，直到你完全理解。",
        ],
        "frustrated": [
            "挫败感确实让人沮丧，但这也是成长的一部分。",
            "让我们换个角度思考这个问题，也许能找到新的解决方案。",
            "你已经很努力了，偶尔的挫折不代表失败。",
        ],
        "lonely": [
            "孤独的感觉确实不好受，但你并不孤单，我在这里。",
            "孤独时，我们往往会想到很多，想聊聊你的想法吗？",
            "有时候我们需要独处，但如果你需要陪伴，我随时在这里。",
        ],
        "grateful": [
            "感恩的心很美好，感谢你愿意分享这份美好。",
            "感恩能让我们更加珍惜身边的一切。",
            "你的感恩之心让我也很感动，谢谢你的分享。",
        ],
        "neutral": [
            "今天感觉怎么样？有什么想聊的吗？",
            "我在这里倾听，无论你想说什么都可以。",
            "有时候平淡的日子也很珍贵，不是吗？",
        ],
    }

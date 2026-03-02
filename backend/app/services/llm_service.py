import logging
from pathlib import Path
from typing import Dict, List, Optional

import httpx

from app.config import settings
from app.models.dialect import DialectType, get_dialect_config
from app.models.session import Message

logger = logging.getLogger("charsiu.llm")

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# 魔搭 ModelScope API-Inference (OpenAI 兼容)
MODELSCOPE_CHAT_URL = f"{settings.modelscope_base_url}/chat/completions"


class LLMService:
    """魔搭 ModelScope API-Inference LLM 对话服务"""

    def __init__(self):
        self.api_key = settings.modelscope_api_key
        self.model = settings.modelscope_model
        self.base_url = settings.modelscope_base_url
        self._prompt_cache: Dict[str, str] = {}

    def _load_system_prompt(self, dialect: DialectType) -> str:
        """加载方言对应的系统提示词"""
        config = get_dialect_config(dialect)
        cache_key = config.prompt_file

        if cache_key in self._prompt_cache:
            return self._prompt_cache[cache_key]

        prompt_path = PROMPTS_DIR / config.prompt_file
        if prompt_path.exists():
            prompt = prompt_path.read_text(encoding="utf-8")
        else:
            prompt = self._default_prompt(dialect)
            logger.warning(f"提示词文件不存在: {prompt_path}，使用默认提示词")

        self._prompt_cache[cache_key] = prompt
        return prompt

    def _default_prompt(self, dialect: DialectType) -> str:
        config = get_dialect_config(dialect)
        return (
            f"你是一个友好的{config.display_name}语音助手，名叫「叉烧」。\n"
            f"你必须完全使用{config.display_name}的口语表达方式来回答用户的问题。\n"
            f"保持回答简洁自然，就像面对面聊天一样。\n"
            f"回答长度控制在 2-3 句话以内。"
        )

    def _build_messages(
        self,
        user_input: str,
        dialect: DialectType,
        history: List[Message],
    ) -> List[dict]:
        """构建 LLM 对话消息"""
        system_prompt = self._load_system_prompt(dialect)
        messages = [{"role": "system", "content": system_prompt}]

        # 添加历史对话 (最近 3 轮，共 6 条消息)
        for msg in history[-6:]:
            messages.append({"role": msg.role, "content": msg.content})

        messages.append({"role": "user", "content": user_input})
        return messages

    async def generate_response(
        self,
        user_input: str,
        dialect: DialectType,
        history: Optional[List[Message]] = None,
    ) -> str:
        """生成方言回答"""
        if not self.api_key:
            logger.warning("ModelScope API Key 未配置，使用模拟 LLM")
            return self._mock_response(user_input, dialect)

        return await self._modelscope_chat(user_input, dialect, history or [])

    async def _modelscope_chat(
        self,
        user_input: str,
        dialect: DialectType,
        history: List[Message],
    ) -> str:
        """调用魔搭 ModelScope API-Inference (OpenAI 兼容格式)"""
        messages = self._build_messages(user_input, dialect, history)
        chat_url = f"{self.base_url}/chat/completions"

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                chat_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 150,
                    "enable_thinking": False,  # Qwen3 非流式调用必须关闭
                },
            )
            response.raise_for_status()
            data = response.json()

        reply = data["choices"][0]["message"]["content"]

        # Qwen3 的 thinking 模式可能返回 <think>...</think> 标签，需要清理
        reply = _strip_thinking_tags(reply)

        logger.info(f"LLM 回答 [{dialect.value}] (model={self.model}): {reply}")
        return reply

    def _mock_response(self, user_input: str, dialect: DialectType) -> str:
        """模拟 LLM 回答 (开发调试用)"""
        mock_replies = {
            DialectType.CANTONESE: "今日天气好好呀！阳光普照，出去行下街啦，唔好成日坐喺屋企。",
            DialectType.TAIWANESE: "今仔日天氣真好！日頭真大，出去行行咧，莫一直坐佇厝內。",
        }
        return mock_replies.get(dialect, "你好！")


def _strip_thinking_tags(text: str) -> str:
    """移除 Qwen3 thinking 模式产生的 <think>...</think> 标签"""
    import re
    # 移除 <think>...</think> 块 (包括换行)
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    return cleaned.strip()


# 全局服务实例
llm_service = LLMService()

"""
联网 Agent 服务 —— 具有思考能力和工具调用的智能代理

功能:
1. 接收 ASR 纠错后的文本
2. 通过 Qwen3 的 thinking 能力判断用户意图
3. 决定是否需要调用工具 (天气查询、菜谱搜索等)
4. 支持流式文本生成 (SSE)
5. 返回结构化结果供 TTS 合成

模型: Qwen3-8B (魔搭 ModelScope API-Inference, OpenAI 兼容格式)
"""
import json
import logging
import re
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional

import httpx

from app.config import settings
from app.models.dialect import DialectType, get_dialect_config
from app.models.session import Message
from app.services.tools.weather_tool import (
    WEATHER_TOOL_DEFINITION,
    get_weather,
)
from app.services.tools.recipe_tool import (
    RECIPE_TOOL_DEFINITION,
    search_recipe,
)

logger = logging.getLogger("charsiu.agent")

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# 工具注册表
TOOL_DEFINITIONS = [
    WEATHER_TOOL_DEFINITION,
    RECIPE_TOOL_DEFINITION,
]

TOOL_EXECUTORS = {
    "get_weather": get_weather,
    "search_recipe": search_recipe,
}


class AgentService:
    """联网 Agent 服务 —— 支持 tool calling 和流式生成"""

    def __init__(self):
        self.api_key = settings.modelscope_api_key
        self.model = settings.agent_model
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
            f"你可以帮用户查询天气、推荐菜谱、日常聊天。\n"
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
        """
        非流式生成回答 (完整流程: 思考 → 工具调用 → 回复)

        返回最终文本
        """
        if not self.api_key:
            logger.warning("ModelScope API Key 未配置，使用模拟回复")
            return self._mock_response(user_input, dialect)

        messages = self._build_messages(user_input, dialect, history or [])

        # 第一轮: 带工具定义的请求 (让模型决定是否调用工具)
        response_text = await self._chat_with_tools(messages)

        return response_text

    async def generate_response_stream(
        self,
        user_input: str,
        dialect: DialectType,
        history: Optional[List[Message]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        流式生成回答

        先尝试 tool calling, 如果需要调用工具则执行工具后再流式生成最终回答。
        """
        if not self.api_key:
            mock = self._mock_response(user_input, dialect)
            for char in mock:
                yield char
            return

        messages = self._build_messages(user_input, dialect, history or [])

        # 第一步: 非流式请求判断是否需要工具调用
        tool_result = await self._check_tool_call(messages)

        if tool_result:
            # 有工具调用结果, 将工具结果加入消息后流式生成最终回答
            messages_with_tool = messages + tool_result
            async for chunk in self._stream_chat(messages_with_tool):
                yield chunk
        else:
            # 无需工具调用, 直接流式生成
            async for chunk in self._stream_chat(messages, with_tools=False):
                yield chunk

    async def _check_tool_call(self, messages: List[dict]) -> Optional[List[dict]]:
        """
        检查是否需要工具调用

        返回: 工具调用相关的消息列表 (assistant + tool), 或 None
        """
        chat_url = f"{self.base_url}/chat/completions"

        try:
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
                        "tools": TOOL_DEFINITIONS,
                        "tool_choice": "auto",
                        "temperature": 0.7,
                        "max_tokens": 200,
                        "enable_thinking": False,
                    },
                )
                response.raise_for_status()
                data = response.json()

            choice = data["choices"][0]
            message = choice["message"]

            # 检查是否有 tool_calls
            tool_calls = message.get("tool_calls")
            if not tool_calls:
                return None

            logger.info(f"Agent 决定调用工具: {[tc['function']['name'] for tc in tool_calls]}")

            # 执行工具调用
            result_messages = [
                {
                    "role": "assistant",
                    "content": message.get("content", ""),
                    "tool_calls": tool_calls,
                }
            ]

            for tc in tool_calls:
                func_name = tc["function"]["name"]
                func_args = json.loads(tc["function"]["arguments"])

                executor = TOOL_EXECUTORS.get(func_name)
                if executor:
                    try:
                        tool_result = await executor(**func_args)
                        logger.info(f"工具 {func_name} 执行成功: {tool_result[:100]}...")
                    except Exception as e:
                        tool_result = f"工具执行失败: {e}"
                        logger.error(f"工具 {func_name} 执行失败: {e}")
                else:
                    tool_result = f"未知工具: {func_name}"

                result_messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": tool_result,
                })

            return result_messages

        except Exception as e:
            logger.error(f"工具调用检查失败: {e}")
            return None

    async def _chat_with_tools(self, messages: List[dict]) -> str:
        """
        带工具的完整对话流程 (非流式)

        1. 发送消息 + 工具定义
        2. 如果模型要调用工具, 执行工具
        3. 将工具结果发回模型生成最终回答
        """
        # 先检查是否需要工具
        tool_messages = await self._check_tool_call(messages)

        if tool_messages:
            # 有工具结果, 生成最终回答
            final_messages = messages + tool_messages
            return await self._simple_chat(final_messages)
        else:
            # 无需工具, 直接对话
            return await self._simple_chat(messages)

    async def _simple_chat(self, messages: List[dict]) -> str:
        """简单的非流式对话"""
        chat_url = f"{self.base_url}/chat/completions"

        try:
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
                        "enable_thinking": False,
                    },
                )
                response.raise_for_status()
                data = response.json()

            reply = data["choices"][0]["message"]["content"]
            reply = _strip_thinking_tags(reply)

            logger.info(f"Agent 回复: {reply[:100]}...")
            return reply

        except Exception as e:
            logger.error(f"Agent 对话失败: {e}")
            return "抱歉，我暂时无法回答你的问题。"

    async def _stream_chat(
        self,
        messages: List[dict],
        with_tools: bool = False,
    ) -> AsyncGenerator[str, None]:
        """流式对话"""
        chat_url = f"{self.base_url}/chat/completions"

        request_body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 150,
            "stream": True,
            "enable_thinking": False,
        }
        if with_tools:
            request_body["tools"] = TOOL_DEFINITIONS

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                async with client.stream(
                    "POST",
                    chat_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=request_body,
                ) as response:
                    response.raise_for_status()

                    buffer = ""
                    async for line in response.aiter_lines():
                        if not line.startswith("data: "):
                            continue

                        data_str = line[6:]  # 去掉 "data: " 前缀
                        if data_str.strip() == "[DONE]":
                            break

                        try:
                            data = json.loads(data_str)
                            delta = data["choices"][0].get("delta", {})
                            content = delta.get("content", "")

                            if content:
                                # 过滤 thinking 标签
                                content = _strip_thinking_tags_partial(content, buffer)
                                if content:
                                    buffer += content
                                    yield content

                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

        except Exception as e:
            logger.error(f"流式对话失败: {e}")
            yield "抱歉，生成回答时出错了。"

    def _mock_response(self, user_input: str, dialect: DialectType) -> str:
        """模拟回答 (开发调试用)"""
        mock_replies = {
            DialectType.CANTONESE: "今日天气好好呀！阳光普照，出去行下街啦，唔好成日坐喺屋企。",
            DialectType.TAIWANESE: "今仔日天氣真好！日頭真大，出去行行咧，莫一直坐佇厝內。",
        }
        return mock_replies.get(dialect, "你好！")


def _strip_thinking_tags(text: str) -> str:
    """移除 Qwen3 thinking 模式产生的 <think>...</think> 标签"""
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    return cleaned.strip()


def _strip_thinking_tags_partial(content: str, buffer: str) -> str:
    """
    流式场景下过滤 thinking 标签

    在流式生成中, <think>...</think> 可能跨多个 chunk,
    需要追踪状态来过滤。简化处理: 如果 buffer 中有未闭合的 <think>,
    则丢弃当前内容直到 </think> 出现。
    """
    full = buffer + content
    # 如果有未闭合的 <think> 标签, 过滤
    if "<think>" in full and "</think>" not in full:
        return ""
    # 清理已完成的 think 块
    cleaned = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
    return cleaned


# 全局服务实例
agent_service = AgentService()

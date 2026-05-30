"""
编程代码助手模型调用模块：
接收前端传来的用户问题或历史对话，调用 Ollama 的 code-teacher 模型并返回回答。
"""

import ollama

MODEL_NAME = "code-teacher"
SYSTEM_PROMPT = (
    "你是一个编程智能体与代码助手，擅长 Python、C++、Go、Rust、Java 等语言。\n"
    "请用清晰易懂的方式讲解代码与思路，提供可运行示例，并指出常见错误与最佳实践。\n"
    "当信息不完整时，先给出合理假设与建议，并提示用户补充环境、语言版本或报错信息。"
)


def _normalize_messages(messages, max_history=20):
    normalized = []
    for message in messages:
        if not isinstance(message, dict):
            continue
        role = message.get("role")
        content = message.get("content")
        if role not in {"system", "user", "assistant"} or not content:
            continue
        normalized.append({"role": role, "content": content})

    if not normalized or normalized[0]["role"] != "system":
        normalized.insert(0, {"role": "system", "content": SYSTEM_PROMPT})
    else:
        normalized[0] = {"role": "system", "content": SYSTEM_PROMPT}

    if max_history is not None and len(normalized) > max_history + 1:
        normalized = [normalized[0]] + normalized[-max_history:]

    return normalized


def get_response(prompt):
    messages = _normalize_messages([{"role": "user", "content": prompt}], max_history=1)
    response = ollama.chat(model=MODEL_NAME, messages=messages)
    return response["message"]["content"]


def get_response_list(prompt, max_history=20):
    messages = _normalize_messages(prompt, max_history=max_history)
    response = ollama.chat(model=MODEL_NAME, messages=messages)
    return response["message"]["content"]


if __name__ == "__main__":
    demo_prompt = "给我一份数据结构与算法的学习大纲"
    print(get_response(demo_prompt))

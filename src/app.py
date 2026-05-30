"""
编程智能体的前端入口：
接收用户问题，调用 services.llm_client 获取回答，并通过 Streamlit 展示。
"""

import streamlit as st

from .services.llm_client import get_response_list
from .storage.db_utils import ChatDatabase

APP_TITLE = "Code Teacher 编程智能体"
WELCOME_TEXT = "你好，我是 Code Teacher 编程智能体，可以回答编程、算法、工程实践相关问题。"


@st.cache_resource
def init_database():
    """初始化数据库连接（使用缓存避免重复连接）"""
    return ChatDatabase()


def run_app():
    st.title(APP_TITLE)
    st.caption("支持代码解释、报错排查、算法思路、工程实践建议等。")

    try:
        db = init_database()
        # 每次启动先校验连接，必要时重连。
        if not db.is_connected():
            st.warning("⚠️ 数据库连接已断开，正在重新连接...")
            if not db.reconnect():
                st.error("❌ 数据库连接失败，请检查数据库配置")
                st.stop()
    except Exception as e:
        st.error(f"❌ 数据库初始化失败: {e}")
        st.stop()

    # 首次加载时从数据库恢复历史对话，保证多轮连续性。
    if 'messages' not in st.session_state:
        loaded_messages = db.load_all_messages(limit=100)

        if loaded_messages and len(loaded_messages) > 0:
            st.session_state.messages = loaded_messages
            st.success(f"✅ 已从数据库加载 {len(loaded_messages)} 条历史记录")
        else:
            welcome_msg = {'role': 'assistant', 'content': f"{WELCOME_TEXT}👋"}
            st.session_state.messages = [welcome_msg]
            if not db.save_message(welcome_msg['role'], welcome_msg['content']):
                st.warning("⚠️ 欢迎语保存失败，但不影响使用")

    # 侧边栏展示统计信息与清空功能。
    with st.sidebar:
        st.header("📊 聊天统计")
        message_count = db.get_message_count()
        st.metric("总消息数", message_count)

        st.divider()

        if st.button("🗑️ 清空所有记录", type="secondary"):
            if db.clear_all_messages():
                welcome_msg = {'role': 'assistant', 'content': f"{WELCOME_TEXT}👋"}
                st.session_state.messages = [welcome_msg]
                db.save_message(welcome_msg['role'], welcome_msg['content'])
                st.success("✅ 已清空所有记录")
                st.rerun()
            else:
                st.error("❌ 清空记录失败")

    # 渲染历史消息记录。
    for message in st.session_state.messages:
        with st.chat_message(message['role']):
            st.markdown(message['content'])

    prompt = st.chat_input('请输入编程问题、代码片段或报错信息: ')

    if prompt:
        user_message = {'role': 'user', 'content': prompt}
        st.session_state.messages.append(user_message)
        st.chat_message('user').markdown(prompt)

        # 用户消息先持久化，方便断线续聊。
        if not db.save_message(user_message['role'], user_message['content']):
            st.warning("⚠️ 消息保存失败，但继续处理")

        with st.spinner('代码智能体正在思考中...'):
            try:
                # 只传最近对话，让回答贴合上下文。
                response = get_response_list(st.session_state.messages)
            except Exception as e:
                st.error(f"❌ AI 处理失败: {e}")
                response = "抱歉，我暂时无法处理您的请求，请稍后重试。"

        assistant_message = {'role': 'assistant', 'content': response}
        st.session_state.messages.append(assistant_message)
        st.chat_message('assistant').markdown(response)

        # 保存助手回复到数据库，确保历史可追溯。
        if not db.save_message(assistant_message['role'], assistant_message['content']):
            st.warning("⚠️ 回复保存失败，但已显示在界面上")


if __name__ == "__main__":
    run_app()

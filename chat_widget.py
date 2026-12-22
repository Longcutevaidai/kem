from pathlib import Path
import streamlit as st

root=Path(__file__).parent

def render_chat(messages, busy=False):
    if not hasattr(st.components,'v2'):
        st.warning('Cập nhật Streamlit theo requirements.txt để sử dụng chat bubble kéo thả.')
        for m in messages[-8:]:
            with st.chat_message('user' if m['role']=='user' else 'assistant'):
                st.write(m['content'])
        return st.chat_input('Hỏi AI về menu...',disabled=busy)
    component=st.components.v2.component('calem_android_chat',html=(root/'chat.html').read_text(),css=(root/'chat.css').read_text(),js=(root/'chat.js').read_text())
    with st.container(key='android_chat'):
        result=component(key='calem_android_widget',data={'messages':messages[-100:],'busy':busy},on_send_change=lambda:None)
    if isinstance(result.send,dict):
        return result.send.get('text')
    return None

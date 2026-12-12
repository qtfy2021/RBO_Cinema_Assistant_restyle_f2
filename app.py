"""Streamlit app: RBO Cinema Guide — HTML page + Python-backend chat.

Architecture:
  1. The original HTML page is rendered via st.components.v1.html (iframe).
  2. The "Ask the Guide" button and chat panel are injected into the PARENT
     page DOM via st.markdown — so position:fixed is relative to the browser
     viewport, not the iframe.
  3. Chat messages are processed by the Python backend (service.py) — no CORS.
  4. st.html injects JS that bridges the chat UI with Streamlit via a hidden
     st.text_input + button click mechanism.
"""
import base64
import json
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from service import run_chat, build_system_prompt

BASE = Path(__file__).parent
ASSETS = BASE / "assets"

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="wide",
               initial_sidebar_state="collapsed")

api_key = os.environ.get("ZHIPU_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("ZHIPU_API_KEY")
    except FileNotFoundError:
        api_key = None

desktop_html = (BASE / "nutcracker-cinema-desktop.html").read_text(encoding="utf-8")

BOT_B64 = base64.b64encode((ASSETS / "bot.png").read_bytes()).decode()
USER_B64 = base64.b64encode((ASSETS / "user.png").read_bytes()).decode()

MOBILE_CSS = """
@media (max-width:768px){
  html{scroll-padding-top:56px}
  body{-webkit-text-size-adjust:100%;padding-bottom:env(safe-area-inset-bottom);min-width:0 !important}
  .wrap{padding:0 20px !important}section{padding:56px 0 !important}
  h2{font-size:34px !important}h3{font-size:22px !important}
  .proto{font-size:10px;line-height:1.4;padding:5px 12px}
  nav .wrap{height:52px;gap:22px;overflow-x:auto;white-space:nowrap;scrollbar-width:none;padding:0 16px !important}
  nav b{font-size:17px;margin-right:0}nav a{font-size:14px}
  .hero{height:calc(100svh - 80px);min-height:560px;max-height:none}
  .hero img,#depth{left:0;right:auto;width:100%;height:calc(100% - 212px);
    -webkit-mask-image:linear-gradient(#000 82%,transparent);
    mask-image:linear-gradient(#000 82%,transparent)}
  .hero img{object-position:50% 100%}
  .hero .text{left:20px;right:20px;bottom:18px;width:auto;text-align:center}
  .hero h1{font-size:clamp(38px,12vw,56px);white-space:nowrap}.hero h1 br{display:none}
  .hero .slogan{font-size:17px;line-height:1.45;margin:10px 0 16px}.hero .sub{display:none}
  .actions{align-items:stretch;gap:8px}.actions .btn{padding:12px}
  .ctrl{position:absolute;right:10px;top:10px;bottom:auto;gap:6px;z-index:5}
  .ctrl button{padding:7px 10px;font-size:11px;background:rgba(0,0,0,.6);border-color:rgba(255,255,255,.5)}
  .facts .wrap{grid-template-columns:1fr 1fr;gap:12px;font-size:15px;padding-top:18px;padding-bottom:18px}
  .tabs{gap:24px}
  .search{grid-template-columns:1fr;gap:12px}.search .btn{height:52px}
  .search label+label select{border-left:1px solid #000}
  input[type=text],select{font-size:16px}
  .chips{gap:4px 16px;margin-bottom:24px}.chips button{padding:6px 0}
  .venue{grid-template-columns:1fr;gap:14px;padding:22px 0}
  .times{gap:8px}.times button{padding:10px;font-size:13px}.times span{font-size:19px}
  .split,.why,.eps{grid-template-columns:1fr;gap:32px}
  .split figure img{aspect-ratio:1}
  .beats li{grid-template-columns:1fr;gap:6px}
  .timing{margin-top:40px;font-size:11px}.timing div{padding:10px 4px;min-width:0}
  .share .tag{font-size:clamp(28px,8.6vw,54px)}
  footer{padding-bottom:104px}
  dialog{width:calc(100vw - 24px);max-height:90svh;padding:24px 20px}
  #intro .gate{padding:0 24px}#intro .gate h2{font-size:clamp(40px,12.5vw,60px)}
  #intro .gate p{font-size:18px}
  #intro .skip{right:16px;top:calc(14px + env(safe-area-inset-top))}
  .bookbar{position:fixed;left:0;right:0;bottom:0;z-index:25;background:#000;
    padding:10px 16px calc(10px + env(safe-area-inset-bottom));
    transform:translateY(100%);transition:transform .3s;visibility:hidden}
  .bookbar.show{transform:none;visibility:visible}.bookbar .btn{display:block;text-align:center;padding:13px}
  .split figure img{object-position:48% 50%}
}
"""

modified_html = desktop_html.replace("</style>", MOBILE_CSS + "\n</style>", 1)

# === Session state for chat ===
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "chat_pending" not in st.session_state:
    st.session_state.chat_pending = ""
if "chat_reply" not in st.session_state:
    st.session_state.chat_reply = ""
if "chat_trigger" not in st.session_state:
    st.session_state.chat_trigger = 0

# === Render the HTML page in an iframe ===
components.html(modified_html, height=900, scrolling=True)

# === Inject chat UI into parent page DOM ===
st.markdown(f"""
<style>
/* Hide Streamlit chrome */
.stApp > header, .stApp > footer, #MainMenu, [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stSidebar"],
[data-testid="collapsedControl"] {{
  display: none !important;
}}
/* Make the iframe fill the page */
.stApp > div:first-child > iframe {{
  position: fixed !important;
  top: 0; left: 0; width: 100% !important;
  height: 100vh !important; border: none !important;
  z-index: 1;
}}

/* Ask the Guide button */
#askGuideBtn {{
  position: fixed; right: 24px; bottom: 24px; z-index: 10000;
  display: inline-block; background: #c8102e; color: #fff;
  border: 1px solid #c8102e; padding: 15px 30px; font-weight: 600;
  font-size: 15px; cursor: pointer; text-decoration: none;
  font-family: 'Inter', Helvetica, Arial, sans-serif;
  box-shadow: 0 4px 12px rgba(0,0,0,.3);
}}
#askGuideBtn:hover {{ background: #9e0b23; border-color: #9e0b23; }}
#askGuideBtn.hidden {{ display: none; }}

/* Chat panel */
#chatPanel {{
  position: fixed; right: 0; top: 0; height: 100vh; width: 380px;
  background: #fff; transform: translateX(100%);
  transition: transform .35s cubic-bezier(.2,.7,.2,1); z-index: 10001;
  box-shadow: -2px 0 16px rgba(0,0,0,.3);
  display: flex; flex-direction: column;
  font-family: 'Inter', Helvetica, Arial, sans-serif;
}}
#chatPanel.open {{ transform: translateX(0); }}
.chatClose {{
  position: absolute; right: 12px; top: 10px; background: none;
  border: none; font-size: 24px; cursor: pointer; color: #fff;
  line-height: 1; z-index: 2;
}}
.chatClose:hover {{ color: #c8102e; }}
.chatHeader {{
  background: #000; color: #fff; padding: 14px 16px;
  display: flex; align-items: center; gap: 10px;
}}
.chatHeader img {{ width: 34px; height: 34px; border-radius: 50%; }}
.chatHeader b {{ font-family: 'Lora', Georgia, serif; font-size: 1rem; display: block; }}
.chatHeader span {{ font-size: .72rem; color: #cfcac6; }}
.chatBody {{
  flex: 1; overflow-y: auto; padding: 12px; background: #14090e;
}}
.chatMsg {{ display: flex; gap: .55rem; align-items: flex-end; margin: .3rem 0; }}
.chatMsg.user {{ flex-direction: row-reverse; }}
.chatMsg .avatar {{
  width: 34px; height: 34px; min-width: 34px; border-radius: 50%;
  overflow: hidden; background: #fff;
}}
.chatMsg .avatar img {{ width: 100%; height: 100%; border-radius: 50%; object-fit: cover; }}
.chatMsg .bubble {{
  flex: 0 1 auto; max-width: 80%; background: #fff; color: #000;
  border-radius: 14px 14px 14px 4px; padding: .6rem .8rem;
  box-shadow: 0 1px 3px rgba(0,0,0,.35); font-size: .9rem; line-height: 1.5;
}}
.chatMsg.user .bubble {{
  background: #c8102e; color: #fff; border-radius: 14px 14px 4px 14px;
}}
.chatMsg.user .bubble * {{ color: #fff; }}
.chatMsg .bubble a {{ color: #c8102e; text-decoration: underline; }}
.chatMsg.user .bubble a {{ color: #fff; }}
.chatInputArea {{
  padding: 10px 12px; border-top: 1px solid #d6d3d0; background: #fff; flex-shrink: 0;
}}
.chatInputRow {{ display: flex; gap: 8px; }}
.chatInputRow input {{
  flex: 1; padding: 10px 12px; border: 1px solid #000; border-radius: 10px;
  font-size: .9rem; font-family: 'Inter', sans-serif;
}}
.chatInputRow input:focus {{ outline: none; border-color: #c8102e; }}
.chatSendBtn {{
  background: #c8102e; color: #fff; border: none; border-radius: 50%;
  width: 40px; height: 40px; cursor: pointer; font-size: 18px;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}}
.chatSendBtn:hover {{ background: #000; }}
.chatSendBtn:disabled {{ opacity: .4; cursor: not-allowed; }}
.chatTyping {{ font-size: .8rem; color: #aaa; padding: .3rem .8rem; font-style: italic; }}
@media (max-width: 768px) {{
  #chatPanel {{ width: 100vw; }}
  #askGuideBtn {{ right: 16px; bottom: 16px; padding: 12px 22px; font-size: 14px; }}
}}
</style>

<button id="askGuideBtn">Ask the Guide</button>

<div id="chatPanel">
  <button class="chatClose" id="chatCloseBtn" aria-label="Close chat">&times;</button>
  <div class="chatHeader">
    <img src="data:image/png;base64,{BOT_B64}" alt="">
    <div><b>RBO Cinema Guide</b><span>AI assistant</span></div>
  </div>
  <div class="chatBody" id="chatBody">
    <div class="chatMsg assistant">
      <div class="avatar"><img src="data:image/png;base64,{BOT_B64}" alt=""></div>
      <div class="bubble">Hi, I'm the RBO Cinema Guide, an AI assistant that recommends productions showing in cinemas and finds screenings near you. I can't book tickets, but I'll link you to the cinema.<br><br>Try asking:<br>- Which production suits me? (first ballet, family outing, opera...)<br>- How long is it, or how does it differ from another?<br>- Where can I watch it? (your town, date and group size)</div>
    </div>
  </div>
  <div class="chatInputArea">
    <div class="chatInputRow">
      <input type="text" id="chatInput" placeholder="Ask about a production or screening">
      <button class="chatSendBtn" id="chatSendBtn">&#9658;</button>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# === Hidden Streamlit widgets for backend communication ===
# When user types in chat and clicks send, JS writes the text to this hidden input
# and clicks the hidden button, triggering a Streamlit rerun.
chat_input_col, chat_btn_col, chat_state_col = st.columns([1, 1, 4])

with chat_input_col:
    hidden_input = st.text_input("chat_hidden_input", key="chat_hidden_input",
                                  label_visibility="collapsed")
with chat_btn_col:
    hidden_btn = st.button("Send", key="chat_hidden_btn",
                           label_visibility="collapsed")
with chat_state_col:
    # Store chat messages as JSON for JS to read
    messages_json = json.dumps(st.session_state.chat_messages, ensure_ascii=False)
    st.text_area("chat_state", value=messages_json, key="chat_state_area",
                 label_visibility="collapsed", height=1)

# === Process chat message on button click ===
if hidden_btn and hidden_input:
    user_msg = hidden_input.strip()
    if user_msg and api_key:
        st.session_state.chat_history.append({"role": "user", "content": user_msg})
        st.session_state.chat_messages.append({"role": "user", "text": user_msg})
        reply, trace = run_chat(st.session_state.chat_history, api_key)
        st.session_state.chat_history.append({"role": "assistant", "content": reply})
        st.session_state.chat_messages.append({"role": "assistant", "text": reply})
        st.session_state.chat_reply = reply
    st.session_state.chat_trigger += 1
    st.rerun()

# === Inject JS to bridge chat UI with Streamlit ===
messages_for_js = json.dumps(st.session_state.chat_messages, ensure_ascii=False)

st.html(f"""
<script>
(function() {{
  const BOT_AV = "data:image/png;base64,{BOT_B64}";
  const USER_AV = "data:image/png;base64,{USER_B64}";
  const panel = document.getElementById('chatPanel');
  const askBtn = document.getElementById('askGuideBtn');
  const closeBtn = document.getElementById('chatCloseBtn');
  const chatBody = document.getElementById('chatBody');
  const chatInput = document.getElementById('chatInput');
  const sendBtn = document.getElementById('chatSendBtn');

  // Open/close
  askBtn.addEventListener('click', function() {{
    panel.classList.add('open');
    askBtn.classList.add('hidden');
    chatInput.focus();
  }});
  closeBtn.addEventListener('click', function() {{
    panel.classList.remove('open');
    askBtn.classList.remove('hidden');
  }});

  // Render messages from backend
  function renderMessages() {{
    let msgs = [];
    try {{
      const stateArea = window.parent.document.querySelector(
        'textarea[aria-label="chat_state"]'
      );
      if (stateArea && stateArea.value) {{
        msgs = JSON.parse(stateArea.value);
      }}
    }} catch(e) {{}}

    // Clear existing messages except the first welcome message
    while (chatBody.children.length > 1) {{
      chatBody.removeChild(chatBody.lastChild);
    }}

    // Add messages from backend (skip the welcome, it's already in HTML)
    for (let i = 0; i < msgs.length; i++) {{
      const m = msgs[i];
      const div = document.createElement('div');
      div.className = 'chatMsg ' + m.role;
      const av = m.role === 'user' ? USER_AV : BOT_AV;
      div.innerHTML = '<div class="avatar"><img src="'+av+'" alt=""></div>'
        + '<div class="bubble">' + m.text.replace(/\\n/g, '<br>') + '</div>';
      chatBody.appendChild(div);
    }}
    chatBody.scrollTop = chatBody.scrollHeight;
  }}

  // Send message: write to hidden Streamlit input and click hidden button
  function sendMessage() {{
    const text = chatInput.value.trim();
    if (!text) return;

    // Find the hidden Streamlit text input and button in the parent document
    const parentDoc = window.parent.document;
    const hiddenInput = parentDoc.querySelector('input[aria-label="chat_hidden_input"]');
    const hiddenBtns = parentDoc.querySelectorAll('button');
    let hiddenBtn = null;
    for (let b of hiddenBtns) {{
      if (b.textContent === 'Send' && b.offsetParent !== null) {{
        hiddenBtn = b;
        break;
      }}
    }}

    if (hiddenInput && hiddenBtn) {{
      // Set the value using React's internal setter
      const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
        window.HTMLInputElement.prototype, 'value'
      ).set;
      nativeInputValueSetter.call(hiddenInput, text);
      hiddenInput.dispatchEvent(new Event('input', {{ bubbles: true }}));
      // Click the button after a short delay to ensure value is set
      setTimeout(function() {{ hiddenBtn.click(); }}, 100);
    }}

    // Show user message immediately
    const div = document.createElement('div');
    div.className = 'chatMsg user';
    div.innerHTML = '<div class="avatar"><img src="'+USER_AV+'" alt=""></div>'
      + '<div class="bubble">' + text.replace(/\\n/g, '<br>') + '</div>';
    chatBody.appendChild(div);
    chatBody.scrollTop = chatBody.scrollHeight;

    // Show typing indicator
    const typingDiv = document.createElement('div');
    typingDiv.className = 'chatMsg assistant';
    typingDiv.id = 'typingIndicator';
    typingDiv.innerHTML = '<div class="avatar"><img src="'+BOT_AV+'" alt=""></div>'
      + '<div class="bubble"><span class="chatTyping">Checking the guide…</span></div>';
    chatBody.appendChild(typingDiv);
    chatBody.scrollTop = chatBody.scrollHeight;

    chatInput.value = '';
  }}

  sendBtn.addEventListener('click', sendMessage);
  chatInput.addEventListener('keydown', function(e) {{
    if (e.key === 'Enter') sendMessage();
  }});

  // Poll for new messages from backend
  let lastMsgCount = 0;
  setInterval(function() {{
    let msgs = [];
    try {{
      const stateArea = window.parent.document.querySelector(
        'textarea[aria-label="chat_state"]'
      );
      if (stateArea && stateArea.value) {{
        msgs = JSON.parse(stateArea.value);
      }}
    }} catch(e) {{}}

    if (msgs.length !== lastMsgCount) {{
      lastMsgCount = msgs.length;
      // Remove typing indicator if present
      const typing = document.getElementById('typingIndicator');
      if (typing) typing.remove();
      renderMessages();
    }}
  }}, 500);

  // Initial render
  renderMessages();
}})();
</script>
""")

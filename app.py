"""Streamlit app: RBO Cinema Guide — full HTML page with chat assistant popup.

Reads the desktop HTML at runtime, injects mobile-responsive CSS (@media query),
an "Ask the Guide" button and a chat assistant panel that opens on click.
The entire page is rendered via st.components.v1.html so the original HTML visuals
(WebGL depth, snow, curtain intro, booking flow) are preserved exactly.
Chat uses JS fetch to call the GLM API directly from the iframe.
"""
import base64
import os
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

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

CHAT_HTML = f"""
<!-- Chat Assistant (inside iframe) -->
<style>
#chatPanel{{
  position:fixed;right:0;top:0;height:100vh;width:380px;
  background:#fff;transform:translateX(100%);
  transition:transform .35s cubic-bezier(.2,.7,.2,1);z-index:9999;
  box-shadow:-2px 0 16px rgba(0,0,0,.3);
  display:flex;flex-direction:column;
  font-family:'Inter',Helvetica,Arial,sans-serif;
}}
#chatPanel.open{{transform:translateX(0)}}
.chatClose{{
  position:absolute;right:12px;top:10px;background:none;
  border:none;font-size:24px;cursor:pointer;color:#000;line-height:1;z-index:2;
}}
.chatClose:hover{{color:#c8102e}}
.chatHeader{{
  background:#000;color:#fff;padding:14px 16px;
  display:flex;align-items:center;gap:10px;
}}
.chatHeader img{{width:34px;height:34px;border-radius:50%}}
.chatHeader b{{font-family:'Lora',Georgia,serif;font-size:1rem;display:block}}
.chatHeader span{{font-size:.72rem;color:#cfcac6}}
.chatBody{{
  flex:1;overflow-y:auto;padding:12px;
  background:#14090e;
}}
.chatMsg{{
  display:flex;gap:.55rem;align-items:flex-end;margin:.3rem 0;
}}
.chatMsg.user{{flex-direction:row-reverse}}
.chatMsg .avatar{{
  width:34px;height:34px;min-width:34px;border-radius:50%;
  overflow:hidden;background:#fff;
}}
.chatMsg .avatar img{{width:100%;height:100%;border-radius:50%;object-fit:cover}}
.chatMsg .bubble{{
  flex:0 1 auto;max-width:80%;background:#fff;color:#000;
  border-radius:14px 14px 14px 4px;padding:.6rem .8rem;
  box-shadow:0 1px 3px rgba(0,0,0,.35);
  font-size:.9rem;line-height:1.5;
}}
.chatMsg.user .bubble{{
  background:#c8102e;color:#fff;border-radius:14px 14px 4px 14px;
}}
.chatMsg.user .bubble *{{color:#fff}}
.chatMsg .bubble a{{color:#c8102e;text-decoration:underline}}
.chatMsg.user .bubble a{{color:#fff}}
.chatInputArea{{
  padding:10px 12px;border-top:1px solid #d6d3d0;background:#fff;
}}
.chatInputRow{{display:flex;gap:8px}}
.chatInputRow input{{
  flex:1;padding:10px 12px;border:1px solid #000;border-radius:10px;
  font-size:.9rem;font-family:'Inter',sans-serif;
}}
.chatInputRow input:focus{{outline:none;border-color:#c8102e}}
.chatSendBtn{{
  background:#c8102e;color:#fff;border:none;border-radius:50%;
  width:40px;height:40px;cursor:pointer;font-size:18px;
  display:flex;align-items:center;justify-content:center;
}}
.chatSendBtn:hover{{background:#000}}
.chatSendBtn:disabled{{opacity:.4;cursor:not-allowed}}
.chatTyping{{
  font-size:.8rem;color:#aaa;padding:.3rem .8rem;font-style:italic;
}}
@media (max-width:768px){{
  #chatPanel{{width:100vw}}
}}
</style>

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

<script>
(function(){{
  const API_KEY = "{api_key or ''}";
  const API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions";
  const MODEL = "glm-4-flash";
  const BOT_AV = "data:image/png;base64,{BOT_B64}";
  const USER_AV = "data:image/png;base64,{USER_B64}";
  const panel = document.getElementById('chatPanel');
  const closeBtn = document.getElementById('chatCloseBtn');
  const body = document.getElementById('chatBody');
  const input = document.getElementById('chatInput');
  const sendBtn = document.getElementById('chatSendBtn');

  let history = [];
  let waiting = false;

  // Listen for open/close messages from parent window button
  window.addEventListener('message', function(e){{
    if(e.data && e.data.type === 'openChat'){{
      panel.classList.add('open');
      input.focus();
    }}
    if(e.data && e.data.type === 'closeChat'){{
      panel.classList.remove('open');
    }}
  }});

  closeBtn.addEventListener('click', function(){{
    panel.classList.remove('open');
    try{{ window.parent.postMessage({{type:'chatClosed'}}, '*'); }}catch(e){{}}
  }});

  function addMsg(role, text){{
    const div = document.createElement('div');
    div.className = 'chatMsg ' + role;
    const av = role === 'user' ? USER_AV : BOT_AV;
    div.innerHTML = '<div class="avatar"><img src="'+av+'" alt=""></div>'
      + '<div class="bubble">'+text.replace(/\\n/g,'<br>')+'</div>';
    body.appendChild(div);
    body.scrollTop = body.scrollHeight;
    return div;
  }}

  async function send(){{
    const text = input.value.trim();
    if(!text || waiting) return;
    if(!API_KEY){{
      addMsg('assistant','Chat is unavailable (no API key set).');
      return;
    }}
    waiting = true;
    sendBtn.disabled = true;
    input.value = '';
    history.push({{role:'user',content:text}});
    addMsg('user', text);
    const botDiv = addMsg('assistant','');
    botDiv.querySelector('.bubble').innerHTML = '<span class="chatTyping">Checking the guide…</span>';

    try{{
      const resp = await fetch(API_URL, {{
        method:'POST',
        headers:{{
          'Content-Type':'application/json',
          'Authorization':'Bearer '+API_KEY
        }},
        body: JSON.stringify({{
          model: MODEL,
          messages: [{{role:'system',content:'You are the RBO Cinema Guide assistant. Recommend productions, find screenings, answer questions about The Nutcracker and other RBO cinema broadcasts. Reply in plain English. Be concise (2-4 sentences). Today is December 2026 in the UK.'}}].concat(history),
          temperature: 0.3,
          max_tokens: 1024
        }})
      }});
      const data = await resp.json();
      const reply = (data.choices && data.choices[0] && data.choices[0].message && data.choices[0].message.content) || '(No reply received. Please try again.)';
      history.push({{role:'assistant',content:reply}});
      botDiv.querySelector('.bubble').innerHTML = reply.replace(/\\n/g,'<br>');
    }}catch(e){{
      botDiv.querySelector('.bubble').innerHTML = '(Connection error. Please try again shortly.)';
    }}
    body.scrollTop = body.scrollHeight;
    waiting = false;
    sendBtn.disabled = false;
  }}

  sendBtn.addEventListener('click', send);
  input.addEventListener('keydown', function(e){{ if(e.key==='Enter') send(); }});

  // === Dynamic iframe height + parent-window "Ask the Guide" button ===
  function resizeIframe(){{
    try{{
      const h = Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);
      const iframes = window.parent.document.querySelectorAll('iframe');
      for(let f of iframes){{
        if(f.contentWindow === window){{
          f.style.height = h + 'px';
          f.setAttribute('height', h);
          f.style.border = 'none';
          break;
        }}
      }}
    }}catch(e){{}}
  }}

  function ensureParentButton(){{
    try{{
      const pdoc = window.parent.document;
      let btn = pdoc.getElementById('askGuideBtn');
      if(btn) return;
      btn = pdoc.createElement('button');
      btn.id = 'askGuideBtn';
      btn.textContent = 'Ask the Guide';
      btn.style.cssText = 'position:fixed;right:24px;bottom:24px;z-index:2147483647;'
        + 'background:#c8102e;color:#fff;border:1px solid #c8102e;'
        + 'padding:14px 28px;font-weight:600;font-size:15px;cursor:pointer;'
        + 'font-family:Inter,Helvetica,Arial,sans-serif;'
        + 'box-shadow:0 4px 12px rgba(0,0,0,.3);border-radius:0;'
        + 'transition:background .2s,transform .2s;';
      btn.onmouseenter = function(){{ btn.style.background='#9e0b23'; btn.style.transform='translateY(-2px)'; }};
      btn.onmouseleave = function(){{ btn.style.background='#c8102e'; btn.style.transform='translateY(0)'; }};
      btn.onclick = function(){{
        window.postMessage({{type:'openChat'}}, '*');
        btn.style.display = 'none';
      }};
      pdoc.body.appendChild(btn);
    }}catch(e){{}}
  }}

  // Re-show parent button when chat closes
  window.addEventListener('message', function(e){{
    if(e.data && e.data.type === 'chatClosed'){{
      try{{
        const btn = window.parent.document.getElementById('askGuideBtn');
        if(btn) btn.style.display = '';
      }}catch(e){{}}
    }}
  }});

  window.addEventListener('load', function(){{
    resizeIframe();
    ensureParentButton();
    setTimeout(resizeIframe, 300);
    setTimeout(resizeIframe, 1000);
    setTimeout(resizeIframe, 3000);
  }});
  window.addEventListener('resize', resizeIframe);
  setInterval(function(){{
    resizeIframe();
    ensureParentButton();
  }}, 2000);
}})();
</script>
"""

modified = desktop_html.replace("</style>", MOBILE_CSS + "\n</style>", 1)
modified = modified.replace("</body>", CHAT_HTML + "\n</body>", 1)

components.html(modified, height=6000, scrolling=False)

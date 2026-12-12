import base64
from pathlib import Path

import streamlit as st

BASE = Path(__file__).resolve().parent.parent
STORYBOOK = BASE / "nutcracker-storybook.html"

st.set_page_config(page_title="Nutcracker Storybook", page_icon="📖", layout="wide")

st.iframe(STORYBOOK, height="stretch", scrolling=True)

st.markdown("""
<style>
.stApp{padding-top:0 !important}
.stApp > header, .stApp > footer, #MainMenu,
[data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stDecoration"], [data-testid="stSidebar"],
[data-testid="collapsedControl"] {
  display: none !important;
}
.stApp iframe {
  position: fixed !important;
  top: 0 !important; left: 0 !important;
  width: 100% !important;
  height: 100vh !important;
  border: none !important;
  z-index: 1 !important;
}
</style>
""", unsafe_allow_html=True)
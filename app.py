"""Optional Streamlit launcher for the canonical RASD static platform."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
HTML = ROOT / "index.html"

st.set_page_config(page_title="RASD | رَصْد", layout="wide", initial_sidebar_state="collapsed")
if not HTML.is_file():
    st.error(f"RASD interface not found: {HTML}")
    st.stop()
html = HTML.read_text(encoding="utf-8")
components.html(html, height=1200, scrolling=True)

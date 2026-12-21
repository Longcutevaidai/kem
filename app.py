import os
import re
import html
import time
from datetime import datetime

import streamlit as st

try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    genai = None
    types = None
    GENAI_AVAILABLE = False


# =========================================================
# CẤU HÌNH
# =========================================================
GEMINI_MODEL = "gemini-3.5-flash-lite"

st.set_page_config(
    page_title="Cây Cà-Lem Của 2 Anh Zai",
    page_icon="🍦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CATEGORIES = [
    "Tất cả",
    "Kem Gelato Ý",
    "Kem Trái Cây",
    "Kem Ly Đặc Biệt",
    "Bánh Kem Lạnh",
    "Topping",
]

PRODUCTS = [

import base64
from pathlib import Path

import streamlit as st

# Black and red "midnight" look with a lava photo behind the page.
# Streamlit has no built-in image background, so this is a small block of CSS.
# To switch it off, set LAVA_BACKGROUND = False at the top of app.py.
#
# The photo is read from assets/lava_bg.jpg. If the file is missing, an animated
# lava glow made only of gradients is used instead.

IMAGE_PATH = Path(__file__).parent / "assets" / "lava_bg.jpg"

IMAGE_BACKGROUND = """
.stApp, div[data-testid="stApp"] {
    background-color: #0A0507 !important;
    background-image:
        linear-gradient(90deg, rgba(10,4,6,0.72) 0%, rgba(10,4,6,0.30) 55%, rgba(10,4,6,0.08) 100%),
        url("__IMG__") !important;
    background-size: 100% 100%, cover !important;
    background-repeat: no-repeat !important;
    background-position: 0 0, 50% 42% !important;
    background-attachment: fixed !important;
    animation: lavadrift 40s ease-in-out infinite alternate;
}
@keyframes lavadrift {
    from { background-position: 0 0, 50% 42%; }
    to   { background-position: 0 0, 50% 78%; }
}
"""

GRADIENT_BACKGROUND = """
.stApp, div[data-testid="stApp"] {
    background-color: #0A0507 !important;
    background-image:
        radial-gradient(ellipse at 50% 40%, rgba(0,0,0,0) 40%, rgba(0,0,0,0.6) 100%),
        linear-gradient(0deg, rgba(200,30,0,0.55) 0%, rgba(200,30,0,0) 30%),
        radial-gradient(ellipse at 50% 50%, rgba(255,235,120,0.95) 0, rgba(255,140,20,0.8) 30%, rgba(255,60,0,0) 70%),
        linear-gradient(90deg, rgba(255,50,0,0) 0%, rgba(255,70,0,0.62) 50%, rgba(255,50,0,0) 100%),
        radial-gradient(ellipse at 50% 50%, rgba(255,235,120,0.85) 0, rgba(255,140,20,0.7) 30%, rgba(255,60,0,0) 70%),
        linear-gradient(90deg, rgba(255,50,0,0) 0%, rgba(255,70,0,0.5) 50%, rgba(255,50,0,0) 100%) !important;
    background-size: 100% 100%, 100% 100%, 200px 320px, 200px 100%, 140px 260px, 140px 100% !important;
    background-repeat: no-repeat, no-repeat, repeat-y, no-repeat, repeat-y, no-repeat !important;
    background-position: 0 0, 0 0, 80% 0, 80% 0, 96% 0, 96% 0 !important;
    background-attachment: fixed !important;
    animation: lavaflow 7s linear infinite;
}
@keyframes lavaflow {
    from { background-position: 0 0, 0 0, 80% 0,     80% 0, 96% 0,      96% 0; }
    to   { background-position: 0 0, 0 0, 80% 320px, 80% 0, 96% -260px, 96% 0; }
}
"""

COMMON = """
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@600;800&display=swap');

@media (prefers-reduced-motion: reduce) {
    .stApp, div[data-testid="stApp"] { animation: none; }
}

/* Let the background show through Streamlit's own layers */
div[data-testid="stAppViewContainer"], div[data-testid="stMain"], header[data-testid="stHeader"] {
    background: transparent !important;
}

/* The content sits on a dark, frosted panel so the text never sinks into the picture */
div[data-testid="stMainBlockContainer"], .block-container {
    background: rgba(8, 4, 6, 0.58);
    backdrop-filter: blur(5px);
    border: 1px solid rgba(255, 70, 40, 0.35);
    border-radius: 18px;
    box-shadow: 0 0 40px rgba(255, 60, 0, 0.25);
}

section[data-testid="stSidebar"], section[data-testid="stSidebar"] > div {
    background: rgba(5, 2, 3, 0.82) !important;
    backdrop-filter: blur(8px);
}
section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(255, 70, 40, 0.4);
    box-shadow: 0 0 30px rgba(255, 40, 0, 0.22);
}

/* Chat bubbles and small grey texts get more contrast */
div[data-testid="stChatMessage"] {
    background: rgba(32, 12, 16, 0.92);
    border: 1px solid rgba(255, 70, 40, 0.22);
    border-radius: 14px;
}
div[data-testid="stCaptionContainer"], div[data-testid="stCaptionContainer"] * {
    color: #EBCFC6 !important;
}

/* A soft dark edge behind every text keeps it readable on the bright parts of the photo */
div[data-testid="stMarkdownContainer"] p, div[data-testid="stMarkdownContainer"] li,
div[data-testid="stMetricValue"], div[data-testid="stMetricLabel"] {
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.9);
}

/* Fairytale, slightly mysterious headings with an ember glow */
h1, h2, h3 {
    font-family: 'Cinzel', Georgia, serif !important;
    letter-spacing: 0.02em;
    text-shadow: 0 0 14px rgba(255, 60, 30, 0.55);
}
"""


@st.cache_resource(show_spinner=False)
def _image_uri():
    # Read the photo once and turn it into text the CSS can use
    if not IMAGE_PATH.exists():
        return None
    data = base64.b64encode(IMAGE_PATH.read_bytes()).decode()
    return f"data:image/jpeg;base64,{data}"


def apply():
    uri = _image_uri()
    background = IMAGE_BACKGROUND.replace("__IMG__", uri) if uri else GRADIENT_BACKGROUND
    st.markdown(f"<style>{background}{COMMON}</style>", unsafe_allow_html=True)
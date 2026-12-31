"""theme.py - the LOOK. Colours, fonts and chart styling live here."""
import streamlit as st

ACCENT = "#a78bfa"   # soft violet, used for every chart
SURFACE = "#0f0d17"  # page background
MUTED = "#8a84a3"    # quiet grey-violet for secondary lines
TEXT = "#cfc9e6"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Fraunces:opsz,wght@9..144,400;9..144,600&display=swap');

.stApp { font-family: 'Inter', sans-serif; }
input, textarea, button { font-family: 'Inter', sans-serif !important; }
h1, h2, h3 { font-family: 'Fraunces', serif !important; font-weight: 600 !important;
             letter-spacing: -0.01em; }
h1 a, h2 a, h3 a { display: none; }

/* sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #151126 0%, #0f0d17 100%);
    border-right: 1px solid rgba(167, 139, 250, 0.15);
}
.brand { font-family: 'Fraunces', serif; font-size: 1.7rem; font-weight: 600;
         color: #c4b0ff; line-height: 1.1; margin-top: 0.5rem; }
.tagline { font-size: 0.7rem; letter-spacing: 0.18em; text-transform: uppercase;
           color: #8a84a3; margin: 0.3rem 0 1.4rem 0; }

/* number tiles */
[data-testid="stMetric"] {
    background: #181526; border: 1px solid rgba(167, 139, 250, 0.18);
    border-radius: 14px; padding: 14px 18px;
}
[data-testid="stMetricLabel"] p { color: #8a84a3; font-size: 0.8rem;
    letter-spacing: 0.06em; text-transform: uppercase; }
[data-testid="stMetricValue"] { color: #c4b0ff; font-weight: 500; }

/* forms and boxes */
[data-testid="stForm"] {
    background: #131023; border: 1px solid rgba(167, 139, 250, 0.18); border-radius: 16px;
}
[data-testid="stExpander"] details {
    border: 1px solid rgba(167, 139, 250, 0.18); border-radius: 14px; background: #131023;
}
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; }
hr { border-color: rgba(167, 139, 250, 0.15) !important; }

/* buttons */
.stButton > button, [data-testid="stFormSubmitButton"] > button { border-radius: 10px; }
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background: linear-gradient(135deg, #7c5cf0, #a78bfa); border: none; color: #fff;
}
footer { visibility: hidden; }
[data-testid="stAppDeployButton"], .stDeployButton { display: none; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def style_chart(fig):
    """Same dark, quiet look for every chart."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=TEXT),
        title=dict(font=dict(size=16)),
        margin=dict(l=10, r=10, t=50, b=10),
        xaxis=dict(gridcolor="rgba(255,255,255,0.06)", zeroline=False),
        yaxis=dict(gridcolor="rgba(255,255,255,0.06)", zeroline=False),
    )
    return fig
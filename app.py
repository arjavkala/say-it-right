"""Run with streamlit run app.py. The browser receives a projection, never the API key."""

import os
from base64 import b64encode

import streamlit as st
from streamlit.components.v2 import component

from hume_client import Budget, Shared
from studio import listener
from studio.session import ROOT, Session
from studio.showcase import example

st.set_page_config(page_title="Say It Right", page_icon="🎙️", layout="wide")
WEB = ROOT / "web"


def setting(name, default):
    if name in os.environ:
        return os.environ[name]
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


@st.cache_resource
def shared_limit(daily):
    return Shared(daily=daily)


key = str(setting("HUME_API_KEY", "")).strip()
shared = shared_limit(int(setting("DAILY_LIMIT", 200)))
s = st.session_state
if "studio" not in s:
    s.studio = Session(
        Budget(int(setting("SESSION_LIMIT", 20))),
        live_seconds=int(setting("LIVE_CLIP_SECONDS", 300)),
    )
    if st.query_params.get("review") == "1":
        cohort = set(listener.cohort(s.studio))
        if cohort:
            seen = cohort.intersection(st.query_params.get("seen", "").split(","))
            s.studio.exposed.update(s.studio.meta[cid]["sha256"] for cid in seen)
            listener.start(s.studio)
studio = s.studio


def dispatch():
    event = s.workbench.event
    if not event or event.get("nonce") == s.get("nonce"):
        return
    s.nonce = event.get("nonce")
    s.feedback = ""
    try:
        studio.handle(event, key, shared)
    except ValueError as exc:
        s.feedback = str(exc)
    except (TypeError, KeyError, AttributeError):
        s.feedback = "Invalid input. Please try again."


font = b64encode((WEB / "inter.woff2").read_bytes()).decode()
st.markdown(
    f"""<style>
@font-face{{font-family:Studio;src:url(data:font/woff2;base64,{font}) format("woff2");font-weight:100 900;font-display:swap}}
[data-testid=stHeader],#MainMenu,footer{{display:none}}
[data-testid=stMainBlockContainer]{{padding:0!important;max-width:none!important}}
[data-testid=stElementContainer]:has(.stMarkdown){{display:none}}
[data-testid=stVerticalBlock]{{gap:0}}
</style>""",
    unsafe_allow_html=True,
)
render = component(
    "order_studio",
    html='<div id="studio"></div>',
    css=(WEB / "styles.css").read_text(),
    js=(WEB / "component.js").read_text(),
)
view = studio.view(bool(key), shared)
if view.get("has_holdout"):
    if studio.demo is None:
        studio.demo = example(studio, False)
    view["demo"] = studio.demo
render(
    data=dict(view, error=s.get("feedback", ""), ack=s.get("nonce", "")),
    key="workbench",
    on_event_change=dispatch,
)

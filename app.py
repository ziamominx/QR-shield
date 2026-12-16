"""QRShield: explainable QR safety scanner."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from qrshield import ui
from qrshield.model import analyze_url
from qrshield.payload import analyze
from qrshield.qr_io import decode_image
from qrshield.redirect import UnsafeTarget, expand_redirects

st.set_page_config(
    page_title="QRShield · QR safety scanner",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ui.inject()
st.markdown(ui.hero(), unsafe_allow_html=True)
st.markdown(
    ui.section(
        "01 · Scanner",
        "Drop a QR image to inspect it",
        "The code is decoded and scored on this device. QRShield never opens links or sends messages.",
    ),
    unsafe_allow_html=True,
)

tab_upload, tab_camera = st.tabs(["Upload image", "Use camera"])
with tab_upload:
    uploaded = st.file_uploader(
        "Choose a QR image",
        type=["png", "jpg", "jpeg", "webp", "bmp"],
        label_visibility="collapsed",
    )
with tab_camera:
    camera = st.camera_input("Or use your camera", label_visibility="collapsed")

source = camera or uploaded


def _render(payload: str, strategy: str, attempts: int):
    result = analyze(payload)
    kind = result["kind"]
    if kind == "url":
        verdict = analyze_url(payload)
        st.markdown(ui.verdict_card(payload, verdict, strategy, attempts), unsafe_allow_html=True)
        if st.checkbox("Optionally inspect HTTP redirects", key=f"redirect_{payload}"):
            with st.spinner("Checking redirects (public HTTP/HTTPS destinations only)…"):
                try:
                    redirect_url = payload if payload.lower().startswith(("http://", "https://")) else "http://" + payload
                    chain = expand_redirects(redirect_url)
                    st.markdown(ui.redirect_card(chain), unsafe_allow_html=True)
                except (UnsafeTarget, OSError, ValueError) as exc:
                    st.error(f"Redirect check stopped: {exc}")
        flags = verdict["flags"]
    else:
        st.markdown(ui.payload_card(payload, result, strategy, attempts), unsafe_allow_html=True)
        flags = result["flags"]
        if kind in ("upi", "crypto"):
            st.markdown(
                ui.note("warn", "Never enter a payment PIN to receive money. Confirm the recipient and amount in your trusted payment app."),
                unsafe_allow_html=True,
            )
        if kind in ("risky_scheme", "sms", "phone", "email"):
            st.markdown(
                ui.note("info", "Scanning can prepare an action in another app. QRShield has not sent a message, started a call, or opened an app."),
                unsafe_allow_html=True,
            )
    if "history" not in st.session_state:
        st.session_state.history = []
    if payload not in [entry["payload"] for entry in st.session_state.history]:
        st.session_state.history.insert(0, {"payload": payload, "kind": kind})
        st.session_state.history = st.session_state.history[:10]


if source:
    try:
        with st.spinner("Decoding QR image…"):
            decoded = decode_image(source.getvalue())
        if decoded.ok:
            for index, payload in enumerate(decoded.payloads):
                if len(decoded.payloads) > 1:
                    st.markdown(ui.code_heading(index + 1), unsafe_allow_html=True)
                _render(payload, decoded.strategy, decoded.attempts)
        else:
            st.error("No QR code could be decoded. Try a sharper, brighter image with the whole code visible.")
    except Exception as exc:
        st.error(f"Could not read this image: {exc}")

if st.session_state.get("history"):
    st.markdown(
        ui.section("02 · History", "Recent scans this session"),
        unsafe_allow_html=True,
    )
    st.markdown(ui.history(st.session_state.history), unsafe_allow_html=True)

with st.expander("About this prototype"):
    st.markdown(ui.about(), unsafe_allow_html=True)

st.markdown(ui.footer(), unsafe_allow_html=True)

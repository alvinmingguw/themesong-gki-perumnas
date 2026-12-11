"""Judge sign-in presentation; authentication stays in the existing service."""
from html import escape
from urllib.parse import urlsplit
import re

import streamlit as st
from services.auth_service import auth_service


_LOGIN_HEADER = """
<style>
.theme-judge-hero{border-radius:20px;background:#26263f;color:#fffaf3;
padding:clamp(19px,5vw,54px);margin-bottom:18px;border:1px solid #544866;position:relative}
.theme-judge-hero p{margin:0!important;color:#eee4d4!important;text-align:left}
.theme-judge-hero h1{color:#fffaf3!important;font-family:Georgia,serif;font-weight:400;
font-size:clamp(38px,7vw,69px);line-height:.98;letter-spacing:-.048em;padding:.19em 0!important}
.theme-judge-hero .theme-judge-kicker{font-size:11px;font-weight:700;letter-spacing:.12em}
.theme-google-action{display:inline-flex;align-items:center;min-height:44px;padding:8px 15px;
color:#26263f!important;background:#facf9b;border-radius:9px;
font-weight:700;text-decoration:none!important;border:1px solid #facf9b}
.theme-google-action:hover{background:#ffe3bc;color:#26263f!important}
.theme-google-action:focus-visible{outline:2px solid currentColor;outline-offset:3px}
</style>
<header class="theme-judge-hero">
<p class="theme-judge-kicker">GKI PERUMNAS · BULAN KELUARGA 2025</p>
<h1>Ruang juri</h1>
<p>Masuk dengan email yang terdaftar untuk melihat dan menilai karya peserta.</p>
</header>
"""


def validate_email(email: str) -> bool:
    return re.fullmatch(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", email) is not None


def same_tab_oauth_url(value):
    """Allow only a normal HTTPS provider URL or the documented local dev origin."""
    if not isinstance(value, str) or not value or len(value) > 8192:
        return None
    if any(char.isspace() or char == "\\" or ord(char) < 32 for char in value):
        return None
    try:
        url = urlsplit(value)
        if not url.hostname or url.username is not None or url.password is not None:
            return None
        if url.scheme == "https" or (url.scheme == "http" and url.hostname in {"localhost", "127.0.0.1", "::1"}):
            return value
    except ValueError:
        pass
    return None


def render_login_page():
    st.markdown(_LOGIN_HEADER, unsafe_allow_html=True)
    google_tab, email_tab = st.tabs(["Google", "Email"])
    with google_tab:
        st.subheader("Masuk dengan Google")
        st.caption("Gunakan email Google yang didaftarkan oleh panitia.")
        oauth_url = same_tab_oauth_url(st.session_state.get("google_oauth_url"))
        if st.button("Siapkan akses Google" if not oauth_url else "Buat tautan baru", key="judge_google_start"):
            st.session_state.pop("google_oauth_url", None)
            with st.spinner("Menyiapkan akses Google…"):
                success = auth_service.login_with_google()
            oauth_url = same_tab_oauth_url(st.session_state.get("google_oauth_url")) if success else None
            if not oauth_url:
                st.error("Tautan Google belum bisa dibuka. Coba lagi.")
        if oauth_url:
            link = escape(oauth_url, quote=True)
            st.markdown(
                f'<a class="theme-google-action" href="{link}" target="_self">Lanjut ke Google</a>',
                unsafe_allow_html=True,
            )
    with email_tab:
        st.subheader("Masuk lewat email")
        with st.form("judge_magic_link"):
            email = st.text_input("Email juri", placeholder="nama@contoh.id", key="judge_magic_email").strip()
            if st.form_submit_button("Kirim tautan masuk", type="primary"):
                if validate_email(email):
                    auth_service.send_magic_link(email)
                else:
                    st.error("Masukkan alamat email yang valid.")
        with st.expander("Sudah punya kata sandi?"):
            with st.form("judge_password_login"):
                user_email = st.text_input("Email terdaftar", key="judge_password_email").strip()
                password = st.text_input("Kata sandi", type="password", key="judge_password")
                if st.form_submit_button("Masuk dengan kata sandi"):
                    if validate_email(user_email) and password:
                        auth_service.login_with_email(user_email, password)
                    else:
                        st.error("Isi email yang valid dan kata sandi.")
    st.caption("Jika email terdaftarmu belum dapat masuk, hubungi panitia lomba.")

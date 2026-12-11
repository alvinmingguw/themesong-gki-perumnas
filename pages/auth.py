import streamlit as st
import sys
import os

# Add the parent directory to the path so we can import from services
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.auth_service import auth_service
from components.login_simple_clean import render_login_page

st.set_page_config(
    page_title="Login - Lomba Cipta Lagu Bulkel 2025",
    page_icon="🔐",
    layout="wide"
)

def render_auth_sidebar():
    with st.sidebar:
        st.header("Lomba Cipta Lagu")
        if st.button("Beranda", key="nav_home"):
            st.session_state.show_info = False
            st.session_state.show_certificate = False
            st.switch_page("app.py")
        if st.button("Info lomba", key="nav_info"):
            st.session_state.show_info = True
            st.session_state.show_certificate = False
            st.switch_page("app.py")
        if st.button("Sertifikat", key="nav_cert"):
            st.session_state.show_info = False
            st.session_state.show_certificate = True
            st.switch_page("app.py")


def main():
    st.markdown("""
    <style>
      [data-testid="stSidebarNav"], .stDeployButton {display:none!important}
      [data-testid="stMainBlockContainer"] {max-width:880px;padding-top:4.25rem}
      @media(max-width:700px){
        [data-testid="stMainBlockContainer"]{padding-top:3.75rem;padding-inline:16px}
      }
    </style>
    """, unsafe_allow_html=True)
    render_auth_sidebar()

    # Handle OAuth callback first (before checking authentication)
    query_params = st.query_params
    if "code" in query_params:
        code = query_params["code"]
        st.info("🔐 Processing Google login...")

        try:
            # Exchange code for session
            success = auth_service.handle_oauth_callback(code)

            if success:
                # Check if user is authorized
                current_user = auth_service.get_current_user()

                if current_user and current_user.get('judge_id'):
                    st.success("✅ Google login successful!")
                    st.info("🔄 Redirecting to main app...")

                    # Clear URL parameters and session state
                    st.query_params.clear()
                    if 'google_oauth_url' in st.session_state:
                        del st.session_state['google_oauth_url']

                    # Auto redirect to dashboard using URL parameter
                    st.markdown("""
                    <meta http-equiv="refresh" content="2; url=/?dashboard=true">
                    <script>
                        // Clear any oauth processing flags
                        sessionStorage.removeItem('oauth_processing');
                        localStorage.removeItem('oauth_processing');

                        // Immediate redirect to dashboard
                        setTimeout(function() {
                            window.location.replace(window.location.origin + '/?dashboard=true');
                        }, 500);

                        // Fallback redirect if first attempt fails
                        setTimeout(function() {
                            if (window.location.search.includes('code=')) {
                                window.location.href = window.location.origin + '/?dashboard=true';
                            }
                        }, 2000);
                    </script>
                    """, unsafe_allow_html=True)

                    # Provide fallback button if JavaScript redirect fails
                    st.markdown("---")
                    col1, col2, col3 = st.columns([1, 2, 1])
                    with col2:
                        if st.button("📊 Lanjutkan ke Dashboard", type="primary", key="manual_redirect_auth"):
                            st.session_state.show_dashboard = True
                            st.switch_page("app.py")

                    # Stop execution
                    st.stop()
                else:
                    # User authenticated but not authorized
                    st.error("❌ Akses ditolak: Email Anda tidak terdaftar sebagai juri")
                    st.info("💡 Silahkan hubungi admin untuk mendapatkan akses ke sistem")

                    # Logout unauthorized user and clear session
                    auth_service.logout()
                    st.query_params.clear()
                    if 'google_oauth_url' in st.session_state:
                        del st.session_state['google_oauth_url']
            else:
                st.error("❌ Google login failed")
                st.query_params.clear()
                if 'google_oauth_url' in st.session_state:
                    del st.session_state['google_oauth_url']

        except Exception as e:
            st.error("Login Google belum berhasil. Silakan coba lagi.")
            st.query_params.clear()
            if 'google_oauth_url' in st.session_state:
                del st.session_state['google_oauth_url']

    current_user = auth_service.get_current_user()
    if current_user:
        st.subheader("Akun sudah masuk")
        if current_user.get("judge_id"):
            if st.button("Buka ruang penilaian", type="primary", key="judge_go_dashboard"):
                st.session_state.show_dashboard = True
                st.switch_page("app.py")
        else:
            st.warning("Email ini belum terdaftar sebagai juri. Hubungi panitia lomba.")
    else:
        render_login_page()

    if st.button("Kembali ke beranda", key="judge_back_home"):
        st.switch_page("app.py")

if __name__ == "__main__":
    main()

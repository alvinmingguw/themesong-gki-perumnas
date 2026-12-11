import ast
from pathlib import Path
from types import ModuleType, SimpleNamespace
import sys
import unittest

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
def role_view(user):
    stm=(ROOT / 'app.py').read_text()
    node=next(x for x in ast.parse(stm).body if isinstance(x,ast.FunctionDef) and x.name=='main')
    events=[]
    def mark(e): return lambda *_a,**_k: events.append(e)
    sidebar=SimpleNamespace(markdown=mark('sidebar'),subheader=mark('admin-label'),
        radio=lambda *_a,**_k:'⚙️ Admin Panel')
    ui=SimpleNamespace(markdown=mark('style'),warning=mark('warning'),sidebar=sidebar,
        query_params={},session_state=SimpleNamespace(show_dashboard=True))
    ui.session_state=type('State',(SimpleNamespace,),{'get':lambda self,key,default=None: getattr(self,key,default)})(
        show_dashboard=True)
    g=dict(st=ui, auth_service=SimpleNamespace(get_current_user=lambda:user, is_impersonating=lambda:False),
        initialize_app=mark('init'),handle_auth_callbacks=mark('callback'),render_landing_page=mark('landing'),
        render_unauthorized_page=mark('denied'),render_main_app=mark('judge'),render_admin_panel=mark('admin'))
    exec(compile(ast.Module(body=[node],type_ignores=[]),'app.py','exec'),g)
    g['main']()
    return events

class ThemeSongTests(unittest.TestCase):
    def test_role_paths(self):
        self.assertIn('landing',role_view(None))
        self.assertNotIn('admin',role_view(None))
        self.assertIn('denied',role_view({'role':'admin'}))
        self.assertIn('judge',role_view({'role':'judge','judge_id':12}))
        self.assertIn('admin',role_view({'role':'admin','judge_id':1}))
    def setUp(self):
        self.calls=[]
        self.original_service = sys.modules.get("services.auth_service")
        self.original_view = sys.modules.get("components.login_simple_clean")
        registry=ModuleType("services.auth_service")
        def mock_google():
            import streamlit as st
            self.calls.append("google")
            st.session_state["google_oauth_url"]="https://example.invalid/auth?hop=1&lang=id"
            return True
        registry.auth_service=SimpleNamespace(login_with_google=mock_google,
          send_magic_link=lambda email:self.calls.append(("email",email)),
          login_with_email=lambda email,_:self.calls.append(("password",email)))
        sys.modules["services.auth_service"]=registry
        sys.modules.pop("components.login_simple_clean",None)
    def tearDown(self):
        for name, original in (("services.auth_service", self.original_service), ("components.login_simple_clean", self.original_view)):
            if original is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = original
    def mount(self):
        at=AppTest.from_string('from components.login_simple_clean import render_login_page\nrender_login_page()').run()
        self.assertEqual(len(at.exception),0)
        return at
    def test_google_ready_same_tab_only(self):
        at=self.mount()
        self.assertEqual(self.calls,[])
        at.button(key='judge_google_start').click().run()
        self.assertEqual(self.calls,['google'])
        anchor=next(e.value for e in at.markdown if 'Lanjut ke Google' in e.value)
        self.assertIn('target="_self"',anchor)
        self.assertIn('&amp;lang=id',anchor)
        self.assertNotIn('Debug',str(at))
    def test_email_validation_and_fake_service(self):
        at=self.mount()
        submit=next(e for e in at.button if e.label=='Kirim tautan masuk')
        submit.click().run()
        self.assertEqual(self.calls,[])
        self.assertTrue(any('valid' in e.value for e in at.error))
        at.text_input(key='judge_magic_email').set_value('demo@example.invalid')
        next(e for e in at.button if e.label=='Kirim tautan masuk').click().run()
        self.assertEqual(self.calls,[('email','demo@example.invalid')])
        at.text_input(key='judge_password_email').set_value('demo@example.invalid')
        at.text_input(key='judge_password').set_value('test-only')
        next(e for e in at.button if e.label=='Masuk dengan kata sandi').click().run()
        self.assertEqual(self.calls[-1],('password','demo@example.invalid'))
    def test_link_validation(self):
        from components.login_simple_clean import same_tab_oauth_url
        for value in (None,"","javascript:void(0)","http://external.example/","https://user@example.invalid/",
                      "https://a.example\n.invalid/",r"https://example.invalid\broken"):
            self.assertIsNone(same_tab_oauth_url(value))
        self.assertEqual(same_tab_oauth_url("https://example.invalid/login"),"https://example.invalid/login")
        self.assertEqual(same_tab_oauth_url("http://localhost:1234/auth"),"http://localhost:1234/auth")

if __name__=="__main__":
    unittest.main()

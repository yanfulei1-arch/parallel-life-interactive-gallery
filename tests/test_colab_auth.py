"""Synthetic-only checks: no user password, real API keys or private media."""
import contextlib
import io
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from build_colab_auth_notebook import build_notebook,RENDER


class FakeBlocks:
    def __init__(self,**kwargs):self.settings=kwargs;self.launch_options=None
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def launch(self,**kwargs):self.launch_options=kwargs


class AuthTests(unittest.TestCase):
    def run_code(self,secret):
        gr=ModuleType('gradio');gr.Blocks=FakeBlocks;gr.rendered=[]
        gr.Markdown=lambda value:gr.rendered.append(value)
        gr.HTML=lambda value:gr.rendered.append(value)
        namespace={};output=io.StringIO()
        with patch.dict(sys.modules,{'gradio':gr}),patch('getpass.getpass',return_value=secret),contextlib.redirect_stdout(output):
            exec(RENDER,namespace)
        return namespace,gr,output.getvalue()

    def test_auth_wraps_real_portfolio_and_age_is_23(self):
        namespace,gr,output=self.run_code('synthetic-fixture-only')
        self.assertEqual(namespace['portfolio_demo'].launch_options['auth'],('YAN FULEI','synthetic-fixture-only'))
        self.assertEqual(namespace['PROFILE_AGE'],23)
        self.assertTrue(any('<iframe' in text and 'parallel-life-interactive-gallery/' in text for text in gr.rendered))
        self.assertTrue(any('23歳' in text for text in gr.rendered))
        self.assertNotIn('synthetic-fixture-only',output)

    def test_empty_password_stops_before_app_launch(self):
        with self.assertRaises(ValueError):self.run_code('')

    def test_public_notebook_has_no_stored_password_or_gemini_api(self):
        notebook=build_notebook();source=json.dumps(notebook)
        self.assertEqual(len(notebook['cells']),3)
        self.assertIn('getpass.getpass',source)
        self.assertNotIn('GEMINI_API_KEY',source)
        self.assertNotIn('google-genai',source)
        self.assertNotIn('userdata.get',source)
        self.assertNotIn('IPython.display',source)
        self.assertTrue(all(not c.get('outputs') for c in notebook['cells']))

    def test_checked_in_notebook_matches_generator(self):
        path=Path(__file__).resolve().parents[1]/'docs/Parallel_Life_JA.ipynb'
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')),build_notebook())


if __name__=='__main__':unittest.main()

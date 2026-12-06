"""Synthetic-only download/error tests and public notebook source checks."""
import ast
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from github_portfolio_media import ensure_github_media


class GitHubPortfolioTests(unittest.TestCase):
    def fixture(self):
        payload=b'synthetic-media-fixture'
        return payload,[{'name':'example.mp4','bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest()}]

    def test_download_and_verified_cache(self):
        payload,manifest=self.fixture();calls=[]
        def fetch(url,timeout):
            calls.append(url)
            return io.BytesIO(payload)
        with tempfile.TemporaryDirectory() as directory:
            first=ensure_github_media(directory,manifest,fetch=fetch)
            second=ensure_github_media(directory,manifest,fetch=fetch)
            self.assertEqual(first['downloaded'],['example.mp4'])
            self.assertEqual(second['ready'],['example.mp4'])
            self.assertEqual(second['downloaded'],[])
            self.assertEqual(len(calls),1)

    def test_bad_data_and_network_failure_are_reported(self):
        _,manifest=self.fixture()
        def offline(*args,**kwargs):raise OSError('synthetic offline')
        with tempfile.TemporaryDirectory() as directory:
            for fetch in (lambda *args,**kwargs:io.BytesIO(b'bad data'),offline):
                result=ensure_github_media(directory,manifest,fetch=fetch)
                self.assertEqual(result['failed'],['example.mp4'])
                self.assertFalse((Path(directory)/'example.mp4').exists())

    def test_paths_cannot_escape_the_cache(self):
        _,manifest=self.fixture();manifest[0]['name']='../escape.mp4'
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):ensure_github_media(directory,manifest)

    def test_notebook_has_autoload_login_video_tab_and_no_saved_secret(self):
        book=json.loads((ROOT/'docs/Portfolio_YAN_FULEI_GitHub.ipynb').read_text(encoding='utf-8'))
        code='\n'.join(''.join(c['source']) for c in book['cells'] if c['cell_type']=='code')
        self.assertNotIn('GEMINI_API_KEY',code)
        self.assertNotIn('google-genai',code)
        self.assertIn('getpass.getpass',code)
        self.assertIn('ensure_github_media(MEDIA_DEST_DIR',code)
        self.assertIn('gr.Tabs(selected="showcase")',code)
        self.assertIn('id="showcase"',code)
        self.assertIn('Age 23',code)
        self.assertTrue(all(not c.get('outputs') for c in book['cells']))
        for c in book['cells']:
            if c['cell_type']=='code':
                source=''.join(c['source'])
                source='\n'.join('pass' if line.startswith('%pip') else line for line in source.splitlines())
                tree=ast.parse(source)
                for node in ast.walk(tree):
                    if isinstance(node,ast.Assign):
                        for target in node.targets:
                            if isinstance(target,ast.Name) and 'password' in target.id.lower():
                                self.assertIsInstance(node.value,ast.Call)


if __name__=='__main__':unittest.main()

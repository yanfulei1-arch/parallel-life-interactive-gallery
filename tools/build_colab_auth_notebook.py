"""Generate the public portfolio notebook without publishing any login secret."""
import json
from pathlib import Path

PUBLIC='https://yanfulei1-arch.github.io/parallel-life-interactive-gallery/'
INSTALL='#@title Gradio の準備（Gemini API は使いません）\n%pip install -q "gradio==6.22.0"\n'
RENDER='''#@title パスワード付きで「平行人生」を開く
import getpass
import gradio as gr

PROFILE_NAME = "YAN FULEI"
PROFILE_AGE = 23
SHOWCASE_URL = "https://yanfulei1-arch.github.io/parallel-life-interactive-gallery/"

auth_username = PROFILE_NAME
auth_password = getpass.getpass("Gradioログイン用パスワード（入力は非表示）: ")
if not auth_password:
    raise ValueError("パスワードを入力してください。認証なしでは公開しません。")

if "portfolio_demo" in globals():
    portfolio_demo.close()

with gr.Blocks(title="平行人生 / YAN FULEI") as portfolio_demo:
    gr.Markdown(f"# 平行人生 — 日本語作品紹介\\n{PROFILE_NAME}｜{PROFILE_AGE}歳｜室蘭工業大学大学院 情報電子工学系専攻")
    gr.HTML(
        f'<iframe src="{SHOWCASE_URL}" title="平行人生の作品紹介" '
        'style="width:100%;height:1200px;border:0;border-radius:8px" '
        'allow="fullscreen" referrerpolicy="no-referrer"></iframe>'
    )

portfolio_demo.launch(
    auth=(auth_username, auth_password),
    auth_message="作品紹介を見るには、ユーザー名とパスワードを入力してください。",
    share=True,
    inline=True,
    height=1000,
)
'''


def build_notebook():
    intro='''# 平行人生 — 日本語作品紹介（ログイン付き）

**YAN FULEI｜23歳｜室蘭工業大学大学院 情報電子工学系専攻**

1. 「Gradio の準備」を実行します。
2. 次のセルを実行し、非表示の入力欄に自分でパスワードを入力します。
3. 表示された Gradio のログイン画面で、ユーザー名 `YAN FULEI` と入力したパスワードを使います。

動画は **2分40秒・日本語字幕（音声なし）**。章を選んで再生でき、実機画像を拡大できます。Unreal 3D本体の操作は元のPCで行います。

**Gemini API や APIキーは使いません。パスワードをNotebookやGitHubに書き込まないでください。**
認証はこのGradioアプリの入口に適用されます。すでに公開したGitHub Pagesの紹介ページ・動画・画像を非公開にする機能ではありません。
Colabの接続が終了するとアプリも停止します。共有する前に、ログイン画面が表示されることを確認してください。
'''
    def cell(kind,ident,text):
        result={'cell_type':kind,'id':ident,'metadata':{},'source':text.splitlines(True)}
        if kind=='code':result.update(execution_count=None,outputs=[])
        return result
    return {'nbformat':4,'nbformat_minor':5,'metadata':{'colab':{'name':'平行人生_日本語作品紹介.ipynb','provenance':[]},
        'kernelspec':{'display_name':'Python 3','name':'python3'},'language_info':{'name':'python'}},
        'cells':[cell('markdown','intro-ja',intro),cell('code','install-gradio',INSTALL),cell('code','showcase-ja',RENDER)]}


def write_notebook(path):
    Path(path).write_text(json.dumps(build_notebook(),ensure_ascii=False,indent=1)+'\n',encoding='utf-8')


if __name__=='__main__':
    write_notebook(Path(__file__).resolve().parents[1]/'docs/Parallel_Life_JA.ipynb')

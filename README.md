# 平行人生 — 日本語作品紹介

既存の Unreal 3D 教室、キャンパス、キャラクターの中で、黒板・木牌・文字の校内放送がプレイヤーを案内します。その体験を、作品集の紹介方法にしました。

[紹介ページ](https://yanfulei1-arch.github.io/parallel-life-interactive-gallery/) · [Colab で開く](https://colab.research.google.com/github/yanfulei1-arch/parallel-life-interactive-gallery/blob/main/docs/Parallel_Life_JA.ipynb) · [日本語動画](assets/native-ja/video-ja.mp4)

**4タブの詳細作品集：[GitHub素材自動読み込み版をColabで開く](https://colab.research.google.com/github/yanfulei1-arch/parallel-life-interactive-gallery/blob/main/docs/Portfolio_YAN_FULEI_GitHub.ipynb)**。動画4本と画像16枚を自動取得し、ログイン後は動画タブを開きます。手動の素材アップロードは不要です。[手順と確認範囲](docs/GITHUB_PORTFOLIO.md)

動画は **2分40秒、日本語字幕、音声なし**。入口の扉、操作、人物と対話、環境と物語、記憶の問いかけ、出口と再開を紹介します。ページと Colab では章を選んで再生でき、黒板の画像を拡大できます。

Colab はGradio準備セルを実行し、次のセルでパスワードを非表示入力して開きます。ユーザー名は `YAN FULEI`、プロフィールは23歳です。Gemini APIやAPIキーは使いません。パスワードはGitHub/Notebookに保存せず、空なら認証なしで起動しません。認証はGradioアプリの入口だけに適用され、既存の公開GitHubページ・動画・画像を非公開にするものではありません。[ログイン付きColabの使い方](docs/COLAB_LOGIN.md)

3D ゲーム本体は元の PC の `START_3D_PORTFOLIO_JA.cmd` から操作します。Colab 上で Unreal は動かしません。現在は Editor PIE の原型です。

2026-12-06：視点回転時の案内の追従遅延を修正。最後の画面はマウスで選択・クリックでき、1・2キーも使えます。[既存の完全工程向け修正 ZIP](assets/native-ja-input-fix.zip) を適用後、日本語ガイドを起動し直してください。

## 確認したこと

- 実際の Unreal PIE で4つの案内を読み、手帳4/4、出口、同じ NPC と場面への再開、終了を確認。
- 元のレベルファイルのハッシュは変更なし。既存の人物・環境モデルを使用。
- FFmpeg で1280×720・24 fpsの動画を書き出し、全体のデコードを確認。
- 1280px / 390px のブラウザで章選択、画像拡大、レイアウトを確認。
- ログイン付きnotebookは合成認証テストを使用。クラウドColabでの新しいパスワード入力・起動は本人の操作後に確認します。

映像は章ごとに収録・編集したもので、連続プレイを主張しません。全画面の文字には明るさ調整を加え、冒頭は同じ実機収録の安定したフレームを使っています。写真・動画の取り込みと自動構築は開発予定。終了と再開は同じ PIE 内の演出原型です。

このリポジトリは展示部分のみ。完全な Unreal 工程、原モデル、重み、個人の原資料や認証情報は含みません。

[日文版の実装と検証](docs/NATIVE_3D_PORTFOLIO_JA.md) · [以前の3D実装](docs/NATIVE_3D_PORTFOLIO_GUIDE_V2.md) · [素材の出典](NOTICE.md)

以前の2Dページは `prototype-2d.html` に残した補助スケッチであり、正式な3Dゲームではありません。

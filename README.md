# NSCo AI Weekly

毎週月曜日に自動更新されるNSCo向けAIニュースダイジェストサイト。

Claude API（web_search付き）でAI業界の最新ニュースを自動収集・キュレーションし、GitHub Actionsで週次PR生成 → レビュー → GitHub Pagesにデプロイする仕組みです。

> **ローカルパス:** OpenClaw 既定ワークスペース直下 `~/.openclaw/workspace/nsco-ai-weekly/`

## 技術スタック

- **フロントエンド:** Vanilla HTML + CSS + JS（フレームワーク不使用）
- **コンテンツ生成:** Python + Anthropic Claude API（claude-sonnet-4-5 + web_search）
- **自動化:** GitHub Actions（毎週月曜 09:00 JST）
- **ホスティング:** GitHub Pages（無料）

## セットアップ手順

### 1. リポジトリの初期化

```bash
cd ~/.openclaw/workspace/nsco-ai-weekly
git init
git add .
git commit -m "feat: initial NSCo AI Weekly site"
```

### 2. GitHub リポジトリ作成

- GitHub で新しいリポジトリを作成（名前: `nsco-ai-weekly`）
- Public または Private（GitHub Pages は Public または有料プランで利用可）

```bash
git remote add origin https://github.com/Kaya229/nsco-ai-weekly.git
git push -u origin main
```

### 3. GitHub Pages 設定

Settings → Pages → Source: **Deploy from a branch** → Branch: `main` / `root`

### 4. Secrets 設定

Settings → Secrets and variables → Actions → New repository secret

| Name | Value |
|------|-------|
| `ANTHROPIC_API_KEY` | Anthropic Console から取得した API キー |

### 5. 初回コンテンツ生成（ローカル）

```bash
cd ~/.openclaw/workspace/nsco-ai-weekly
cp .env.example .env
# .env に実際のAPIキーを記入

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# .env を環境変数に読み込んでから実行
set -a && source .env && set +a
python scripts/generate.py
python scripts/build.py
open index.html
```

### 6. 動作確認

- GitHub Actions タブで `Weekly AI News Update` ワークフローを手動実行（Run workflow）
- Pull Request が自動作成されることを確認
- レビュー後マージし、GitHub Pages でサイトを確認

## 毎週の運用フロー（自動）

1. **毎週月曜 09:00 JST:** GitHub Actions が自動起動（cron `0 0 * * 1` UTC）
2. Claude API（`secrets.ANTHROPIC_API_KEY` を使用）でニュース収集・コンテンツ生成
3. `weekly/YYYY-WXX` ブランチに変更をコミットし、Pull Request を自動作成
4. 担当者が PR をレビュー・マージ（5〜10分）
5. main マージ後、GitHub Pages が自動デプロイ（1〜2分）

## ディレクトリ構成

```
nsco-ai-weekly/
├── index.html                  # メインサイト（毎週ビルドで更新）
├── style.css                   # スタイルシート
├── script.js                   # フィルタ・アコーディオン・アニメーション
├── data/
│   └── news.json               # 全週次データ（追記型）
├── scripts/
│   ├── generate.py             # Claude API コンテンツ生成
│   ├── build.py                # news.json → index.html ビルド
│   └── prompts.py              # Claude プロンプト定義
├── .github/
│   └── workflows/
│       └── weekly_update.yml   # GitHub Actions ワークフロー
├── .env.example                # 環境変数テンプレート
├── .gitignore                  # .env / .venv / __pycache__ を除外
├── requirements.txt            # Python 依存関係
└── README.md                   # このファイル
```

## コスト目安

| 項目 | 費用 |
|------|------|
| GitHub Actions | 無料枠内（月2000分、本ワークフローは約3〜5分/週） |
| Anthropic API | 約$0.10〜$0.30/回（web_search込み） |
| GitHub Pages | 無料 |

## カスタマイズ

- **カテゴリ変更:** `scripts/prompts.py` の `NEWS_SEARCH_PROMPT` 内カテゴリ定義を編集
- **デザイン変更:** `style.css` のCSS変数（`:root`）を編集
- **配信頻度変更:** `.github/workflows/weekly_update.yml` の cron 式を編集

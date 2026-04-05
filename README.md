# NSCo AI Weekly

毎週月曜日に自動更新されるNSCo向けAIニュースダイジェストサイト。

Google Gemini API（Google 検索グラウンディング付き、`gemini-3-flash-preview`）でAI業界の最新ニュースを自動収集・キュレーションし、GitHub Actionsで週次PR生成 → レビュー → GitHub Pagesにデプロイする仕組みです。

> **ローカルパス:** OpenClaw 既定ワークスペース直下 `~/.openclaw/workspace/nsco-ai-weekly/`

## 技術スタック

- **フロントエンド:** Vanilla HTML + CSS + JS（フレームワーク不使用）
- **コンテンツ生成:** Python + Google Gemini API（`gemini-3-flash-preview` + Google 検索グラウンディング）
- **自動化:** GitHub Actions（毎週月曜 09:00 JST） + OpenClaw（通知・レビュー補助）
- **通知:** Discord Webhook（PR 作成時に自動通知）
- **品質チェック:** `scripts/review.py`（CI 自動実行 + OpenClaw から手動実行可）
- **ホスティング:** GitHub Pages（無料）。Vercel への接続は任意

### Vercel 連携時の注意（コミット作者メール）

Vercel が GitHub と連携している場合、**コミットの author / committer のメールアドレスが GitHub アカウントと一致している必要**があります。macOS の自動生成メール（例: `user@hostname.local`）のままコミットすると、デプロイが次の理由で失敗します。

> No GitHub account was found matching the commit author email address

**対処:** このリポジトリで作業する前に、GitHub の [メール設定](https://github.com/settings/emails) にある **検証済みメール**、または **noreply**（`ID+username@users.noreply.github.com` など）を設定してください。

```bash
cd /path/to/nsco-ai-weekly
git config user.email "YOUR_VERIFIED_OR_NOREPLY_EMAIL"
git config user.name "Your Name"
```

リポジトリ直下の `vercel.json` は、ルートの静的ファイル（`index.html` 等）をそのまま配信するための設定です。`requirements.txt` があると Vercel が Python プロジェクトと誤判定しやすいため、ビルド・インストールをスキップする内容にしています。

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

| Name | Value | 必須 |
|------|-------|:----:|
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) などで取得した API キー | Yes |
| `DISCORD_WEBHOOK_URL` | Discord チャンネルの Webhook URL（通知用） | No |
| `RESEND_API_KEY` | [Resend](https://resend.com) API キー（**GitHub Actions からの送信に推奨**） | No |
| `RESEND_FROM` | Resend で検証済みの送信元（例: `NSCo AI Weekly <news@yourdomain.com>`） | `RESEND_API_KEY` 使用時は必須 |
| `SMTP_HOST` | 社内 / Gmail 等の SMTP（ランナーから到達できる場合のみ） | No |
| `SMTP_PORT` | SMTP ポート（未設定時は 587） | No |
| `SMTP_USER` | SMTP 認証ユーザー | No |
| `SMTP_PASS` | SMTP パスワード / アプリパスワード | No |

**週次メール（GitHub Actions）:** `RESEND_API_KEY` が設定されているときは **Resend の HTTPS API** を使います（外向き SMTP 接続は不要）。社内メールサーバは多くの場合 GitHub のランナー IP から遮断されるため、Actions では Resend（または SendGrid 等の同様の API）を使う構成を推奨します。`RESEND_*` が無い場合のみ `SMTP_*` にフォールバックします。

週次生成はデフォルトでモデル `gemini-3-flash-preview` を使います。ローカルでは環境変数 `GEMINI_MODEL` で上書きできます。

Discord Webhook の作成方法: Discord サーバー設定 → 連携サービス → ウェブフック → 新しいウェブフック

通知内容（`scripts/discord_embed.py` が生成）:

- **運用状況:** 生成〜品質チェック完了、Actions の Run リンク
- **PR:** レビュー・マージ用リンク
- **本番サイト:** GitHub Pages の URL（**マージ後**に反映）
- **この PR ブランチの `index.html`:** GitHub 上でファイルを開く
- **簡易 HTML プレビュー:** htmlpreview（CSS が崩れる場合あり）
- **今週の `news.json`:** データ確認用
- **今週の見出し** と **各記事の原文リンク**（`source_url`）一覧

### 5. 初回コンテンツ生成（ローカル）

```bash
cd ~/.openclaw/workspace/nsco-ai-weekly
cp .env.example .env
# .env に GEMINI_API_KEY を記入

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

## 毎週の運用フロー（ハイブリッド自動化）

```
月曜 09:00 JST
  │
  ▼  GitHub Actions
  ├─ generate.py  → Gemini API でニュース収集
  ├─ build.py     → index.html 再構築
  ├─ review.py    → 品質チェック（結果を PR に記載）
  ├─ PR 作成      → weekly/YYYY-WXX ブランチ
  └─ Discord 通知 → レビュー依頼を Webhook で送信
       │
       ▼  OpenClaw (オプション)
       ├─ 「PR確認して」→ エージェントが PR を読んでレビュー
       └─ 「今週分を手動で生成して」→ ローカルで generate + build
            │
            ▼  人間
            └─ PR をマージ → GitHub Pages 自動デプロイ
                              → 購読者へメール（weekly-update ラベル付きマージ時、`RESEND_*` または `SMTP_*` 設定時）
```

1. **毎週月曜 09:00 JST:** GitHub Actions が自動起動（cron `0 0 * * 1` UTC）
2. Gemini API（`secrets.GEMINI_API_KEY` を使用）でニュース収集・コンテンツ生成
3. `scripts/review.py` が品質チェックを実行、結果を PR 本文に埋め込み
4. `weekly/YYYY-WXX` ブランチに変更をコミットし、Pull Request を自動作成
5. Discord Webhook で通知（`DISCORD_WEBHOOK_URL` 設定時）
6. 担当者が PR をレビュー・マージ（OpenClaw エージェントにレビュー補助を依頼可能）
7. main マージ後、GitHub Pages が自動デプロイ（1〜2分）
8. 週次 PR に `weekly-update`（または `weekly-news`）ラベルが付いたままマージされた場合、Actions の **Weekly Newsletter Notification** が購読者へメール送信（`RESEND_API_KEY` + `RESEND_FROM` または `SMTP_*` と `config/newsletter-subscribers.json`）

## ディレクトリ構成

```
nsco-ai-weekly/
├── index.html                  # メインサイト（毎週ビルドで更新）
├── style.css                   # スタイルシート
├── script.js                   # フィルタ・アコーディオン・アニメーション
├── data/
│   └── news.json               # 全週次データ（追記型）
├── scripts/
│   ├── generate.py             # Gemini API コンテンツ生成
│   ├── build.py                # news.json → index.html ビルド
│   ├── review.py               # 品質チェック（CI + ローカル兼用）
│   ├── discord_embed.py        # Discord 通知ペイロード（CI）
│   ├── send-newsletter-notification.ts  # メール通知（Resend API 優先、なければ nodemailer SMTP）
│   └── prompts.py              # 生成プロンプト定義
├── config/
│   └── newsletter-subscribers.json  # 週次メール購読者リスト
├── .github/
│   └── workflows/
│       ├── weekly_update.yml          # 月曜自動生成 + PR + Discord
│       └── weekly-newsletter-notify.yml  # main マージ後のメール配信
├── .openclaw/
│   └── instructions.md         # OpenClaw エージェント用インストラクション
├── .env.example                # 環境変数テンプレート
├── .gitignore                  # .env / .venv / __pycache__ を除外
├── requirements.txt            # Python 依存関係
└── README.md                   # このファイル
```

## コスト目安

| 項目 | 費用 |
|------|------|
| GitHub Actions | 無料枠内（月2000分、本ワークフローは約3〜5分/週） |
| Gemini API | 利用プラン・モデルに依存（Google AI Studio の料金表を参照） |
| GitHub Pages | 無料 |

## カスタマイズ

- **カテゴリ変更:** `scripts/prompts.py` の `NEWS_SEARCH_PROMPT` 内カテゴリ定義を編集
- **デザイン変更:** `style.css` のCSS変数（`:root`）を編集
- **配信頻度変更:** `.github/workflows/weekly_update.yml` の cron 式を編集
- **メール通知の手動検証:** `weekly-update`（または `weekly-news`）ラベル付きの PR を `main` にマージすると `Weekly Newsletter Notification` が実行されます

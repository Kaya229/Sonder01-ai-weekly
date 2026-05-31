# Sønder01 AI Weekly

「テクノロジーで、人間らしさを取り戻す」—— 忙しさから解放され、創造的な日々を生きるためのAIニュースメディア。

Google Gemini API（Google 検索グラウンディング付き）を使用し、Sønder01 ブランドの視点で世界中のAI動向をキュレーションします。毎週月曜日に自動生成され、人が本来向き合うべき思考の「余白」を作るためのインサイトをお届けします。

## ブランドアイデンティティ

- **Mission:** 日々の定型的な忙しさから人を解放し、他者の気持ちを感じ、創造的な日々を生きられるようにする。
- **Voice:** 直接的、共感的、明確、控えめな自信。
- **Design:** 余白を活かしたエディトリアルなデザイン。Cormorant Garamond と DM Sans/Mono によるタイポグラフィ。

## 技術スタック

- **フロントエンド:** Vanilla HTML + CSS + JS (Sønder01 Design System)
- **コンテンツ生成:** Python + Google Gemini API (Google 検索グラウンディング)
- **自動化:** GitHub Actions (毎週月曜 09:00 JST)
- **通知:** Discord Webhook + メール通知 (Resend API)

## セットアップ手順

### 1. 環境準備

```bash
cp .env.example .env
# .env に GEMINI_API_KEY を記入してください
```

### 2. コンテンツ生成とビルド（ローカル）

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 生成とビルドの実行
python scripts/generate.py
python scripts/build.py
open index.html
```

## 運用フロー

1. **自動生成:** 毎週月曜 09:00 JST に GitHub Actions が起動。
2. **キュレーション:** `scripts/prompts.py` に定義された Sønder01 ブランドボイスに基づき、Gemini がニュースを厳選・要約。
3. **PR作成:** 内容を確認するための Pull Request が自動作成される。
4. **レビュー:** 管理者が内容（表記やトーン）を確認。
5. **配信:** マージ後、GitHub Pages にデプロイされ、購読者へニュースレターが送信される。

## ディレクトリ構成

```
.
├── index.html                  # メインサイト
├── style.css                   # Sønder01 Design System Styles
├── script.js                   # UI Interaction Logic
├── templates/                  # サイト生成用テンプレート
├── scripts/                    # 各種スクリプト（生成・ビルド・プロンプト等）
├── data/                       # 蓄積されたニュースデータ
└── AGENT_PROMPT.md             # AIエージェント向け運用ガイド
```

## 職責とクレジット

本プロジェクトは **Sønder01** のビジョンを具現化するために構築されました。AIが当たり前になった世界で、最も人間的な企業であり続けるための挑戦の一環です。

---
*Sønder01 — AI for Humanity.*

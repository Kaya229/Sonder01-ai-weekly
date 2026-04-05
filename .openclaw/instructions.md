# NSCo AI Weekly — OpenClaw Agent Instructions

このプロジェクトは毎週月曜 09:00 JST に GitHub Actions で自動更新される AI ニュースダイジェストサイトです。

## できること

### 週次レビュー
「今週のレビューして」と言われたら:
1. `data/news.json` の最新週を読む
2. `python scripts/review.py` を実行して品質チェック
3. 結果をユーザーに報告
4. 問題があれば修正案を提示

### 手動生成
「今週分を生成して」と言われたら:
1. `.env` から ANTHROPIC_API_KEY を環境変数に読み込む: `set -a && source .env && set +a`
2. `.venv/bin/python scripts/generate.py` を実行
3. `.venv/bin/python scripts/build.py` を実行
4. `.venv/bin/python scripts/review.py` で品質チェック
5. 結果を報告し、コミット・プッシュの許可を求める

### PR 確認
「PR 確認して」と言われたら:
1. `gh pr list --label weekly-update` で未マージ PR を確認
2. PR の差分を取得して内容をレビュー
3. 品質に問題なければ承認を提案

## 品質基準
- 記事数: 5〜10件
- hero_title: 日本語で自然、ビジネスパーソン向け
- summary: 約500字
- featured: ちょうど1件
- カテゴリ: モデルリリース / 規制・ガバナンス / 日本市場 / ツール・製品 / 研究・技術 / 企業・投資
- source_url: 実在する URL

## ファイル構成
- `scripts/generate.py` — Claude API でニュース収集・構造化
- `scripts/build.py` — news.json → index.html ビルド
- `scripts/review.py` — 品質チェック（`--discord` で webhook ペイロード出力）
- `data/news.json` — 全週データ（追記型、削除禁止）

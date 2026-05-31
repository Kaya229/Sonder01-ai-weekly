# Sønder01 AI Weekly 週次更新プロンプト

以下をAntigravity（またはCursor）エージェントに提供して実行してください。

---

## プロンプト本文

```
Sønder01 AI Weekly の週次更新を実行してください。以下の手順を順番に行ってください。

## プロジェクト情報
- ブランド: Sønder01（ソンダーオーワン）
- ミッション: テクノロジーで、人間らしさを取り戻す。
- 技術: Python + Google Gemini API (Google 検索グラウンディング) → 静的HTML生成

## 実行手順

### Step 1: 環境準備
1. ディレクトリ内の `.env` ファイルを確認（GEMINI_API_KEY が必要）。
2. `pip install -r requirements.txt` で最新の依存関係をインストール。

### Step 2: コンテンツ生成
1. `python scripts/generate.py` を実行。
2. Gemini が Sønder01 ブランドボイスに基づき、今週のAIニュースを分析・要約します。
3. 結果が `data/news.json` に正しく追記されたか確認。

### Step 3: HTMLビルド
1. `python scripts/build.py` を実行。
2. `templates/index.html.template` を元に、新しい `index.html` が構築されます。

### Step 4: 品質確認 (Sønder01 Brand Check)
生成された内容がブランドガイドラインに沿っているか確認してください：
1. `Sønder01` の表記が正確か（ø、スペースなし）。
2. コピーが煽り（「最先端！」「革新的！」等）を排した、誠実で深みのある表現になっているか。
3. `summary` が「状況への共感 → 事実の直接的な提示 → 人間への余白（インサイト）」の構成になっているか。

### Step 5: Git コミット & プッシュ
1. 以下の形式でコミットしてください：
   ```
   content: weekly update YYYY-WXX
   ```
2. リポジトリにプッシュ。

## 完了報告
以下の項目を報告してください：
- 更新週 (YYYY-WXX)
- 選定記事数
- 今週のインサイトの要約
```

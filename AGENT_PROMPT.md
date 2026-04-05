# NSCo AI Weekly 週次更新プロンプト

以下をCursorエージェントにコピペして実行してください。

---

## プロンプト本文

```
NSCo AI Weeklyの週次更新を実行してください。以下の手順を順番に行ってください。

## プロジェクト情報
- リポジトリ: /Users/tyler_mac/NSCo-AI情報/nsco-ai-weekly
- GitHub: https://github.com/Kaya229/nsco-ai-weekly
- 技術: Python + Google Gemini API (gemini-3-flash-preview + Google 検索) → 静的HTML生成 → GitHub Pages

## 実行手順

### Step 1: 環境準備
1. `nsco-ai-weekly` ディレクトリに移動
2. `.env` ファイルが存在するか確認。なければ `.env.example` をコピーして作成し、GEMINI_API_KEY の設定を私に確認する
3. `pip install -r requirements.txt` で依存関係をインストール
4. `.env` から GEMINI_API_KEY を読み込んで環境変数にセットする

### Step 2: コンテンツ生成
1. `python scripts/generate.py` を実行
2. Gemini API が Google 検索グラウンディングで最新AIニュースを収集し、`data/news.json` に今週分を追記する
3. 実行結果を確認 — 「Successfully generated YYYY-WXX with N articles」が表示されれば成功
4. エラーが出た場合:
   - GEMINI_API_KEY 未設定 → `.env` を確認して再実行
   - APIエラー → エラー内容を報告して私に確認を求める

### Step 3: HTMLビルド
1. `python scripts/build.py` を実行
2. `data/news.json` の内容から `index.html` を再構築する
3. 「Built index.html with N articles」が表示されれば成功

### Step 4: 品質確認
生成されたコンテンツの品質を確認する:
1. `data/news.json` を読んで、最新週のデータを確認:
   - 記事が5〜10件あるか
   - `hero_title` が日本語で自然か
   - `summary` が500字程度でビジネスパーソン向けに書かれているか
   - 各記事の `source_url` が実在しそうなURLか
   - `featured: true` の記事が1件だけか
   - カテゴリが「モデルリリース|規制・ガバナンス|日本市場|ツール・製品|研究・技術|企業・投資」のいずれかか
2. 問題があれば報告する

### Step 5: Git コミット & プッシュ
1. `git diff --stat` で変更ファイルを確認（`data/news.json` と `index.html` が変更されているはず）
2. 以下のコミットメッセージでコミット:
   ```
   content: weekly update YYYY-WXX
   ```
   （YYYY-WXXは実際の週ID、例: 2026-W15）
3. `git push origin main` でプッシュ

### Step 6: 完了報告
以下のフォーマットで結果を報告:
- 更新週: YYYY-WXX
- 記事数: N件
- featured記事: [タイトル]
- hero_title: [見出し]
- コミット: [ハッシュ]
- GitHub Pages: https://kaya229.github.io/nsco-ai-weekly/

## 注意事項
- GEMINI_API_KEY が未設定の場合は必ず私に確認すること（勝手にスキップしない）
- generate.pyの実行には30秒〜2分かかることがある（検索グラウンディング含む）
- news.jsonは追記型 — 既存の週データを消さないこと
- エラーが起きたら自己判断で修正せず、まず報告すること
```

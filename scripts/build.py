"""
NSCo AI Weekly — Static HTML builder.
Reads data/news.json and rebuilds index.html with current content.
"""

import json
import sys
from pathlib import Path
from html import escape

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"
INDEX_HTML = BASE_DIR / "index.html"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="NSCo AI Weekly — NSCo向けAI業界週次ダイジェスト">
  <title>NSCo AI Weekly</title>
  <script>try{if(localStorage.getItem('nsco-theme')==='dark')document.documentElement.setAttribute('data-theme','dark')}catch(e){}</script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="style.css">
</head>
<body>

  <header class="site-header" id="site-header">
    <div class="container">
      <a href="/" class="logo">NSCo <span class="logo-accent">AI Weekly</span></a>
      <nav class="nav">
        <a href="#digest">今週号</a>
        <a href="#archive">アーカイブ</a>
        <a href="https://www.nationalsoftware.co.jp" target="_blank">NSCo.jp</a>
        <div class="theme-toggle">
          <button class="theme-toggle-option active" id="theme-light" aria-label="ライトモード">Light</button>
          <button class="theme-toggle-option" id="theme-dark" aria-label="ダークモード">Dark</button>
        </div>
      </nav>
    </div>
  </header>

  <section class="hero" id="digest">
    <div class="container">
      <div class="hero-meta">
        <span class="week-tag">{{WEEK_LABEL}}</span>
        <span class="update-badge">毎週月曜更新</span>
      </div>
      <h1 class="hero-title">{{HERO_TITLE}}</h1>
      <p class="hero-summary">{{SUMMARY}}</p>
    </div>
  </section>

  <section class="articles-section">
    <div class="container">
      <div class="articles-header">
        <h2 class="section-heading">今週のおすすめ記事</h2>
        <div class="view-controls">
          <button class="view-btn active" id="grid-btn" aria-label="グリッド表示">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <rect x="0" y="0" width="7" height="7"/><rect x="9" y="0" width="7" height="7"/>
              <rect x="0" y="9" width="7" height="7"/><rect x="9" y="9" width="7" height="7"/>
            </svg>
          </button>
          <button class="view-btn" id="list-btn" aria-label="リスト表示">
            <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
              <rect x="0" y="1" width="16" height="2"/><rect x="0" y="7" width="16" height="2"/>
              <rect x="0" y="13" width="16" height="2"/>
            </svg>
          </button>
        </div>
      </div>

      <div class="filter-bar">
        <button class="filter-btn active" data-filter="all">ALL</button>
        <button class="filter-btn" data-filter="モデルリリース">モデルリリース</button>
        <button class="filter-btn" data-filter="規制・ガバナンス">規制・ガバナンス</button>
        <button class="filter-btn" data-filter="日本市場">日本市場</button>
        <button class="filter-btn" data-filter="ツール・製品">ツール・製品</button>
        <button class="filter-btn" data-filter="研究・技術">研究・技術</button>
        <button class="filter-btn" data-filter="企業・投資">企業・投資</button>
      </div>

      <div class="articles-grid" id="articles-grid">
{{ARTICLES_HTML}}
      </div>
    </div>
  </section>

  <section class="archive-section" id="archive">
    <div class="container">
      <h2 class="section-heading">週別アーカイブ</h2>
      <div class="archive-list" id="archive-list">
{{ARCHIVE_HTML}}
      </div>
    </div>
  </section>

  <footer class="site-footer">
    <div class="container">
      <div class="footer-left">
        <span class="footer-logo">NSCo AI Weekly</span>
        <span class="footer-copy">&copy; 2025 NSCo. 毎週月曜日更新。</span>
      </div>
      <div class="footer-right">
        <span class="powered-badge">Powered by Claude API</span>
      </div>
    </div>
  </footer>

  <script src="script.js"></script>
</body>
</html>"""


def load_data():
    if not NEWS_JSON.exists():
        print(f"ERROR: {NEWS_JSON} not found. Run generate.py first.", file=sys.stderr)
        sys.exit(1)

    with open(NEWS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not data.get("weeks"):
        print("ERROR: news.json has no weeks data.", file=sys.stderr)
        sys.exit(1)

    return data


def generate_articles_html(articles):
    parts = []
    for article in articles:
        featured_class = " featured" if article.get("featured") else ""
        category = escape(article.get("category", ""))
        title = escape(article.get("title", ""))
        excerpt = escape(article.get("excerpt", ""))
        reason = escape(article.get("reason", ""))
        source_name = escape(article.get("source_name", ""))
        source_url = escape(article.get("source_url", "#"))
        pub_date = escape(article.get("published_date", ""))
        image_url = article.get("image_url", "")

        reason_html = ""
        if reason:
            reason_html = f'\n       <p class="card-reason">{reason}</p>'

        if image_url:
            image_html = f"""     <div class="card-image-wrap" data-cat="{category}">
       <img class="card-image" src="{escape(image_url)}" alt="{title}" loading="lazy">
       <div class="card-image-overlay"></div>
       <span class="card-image-category">{category}</span>
     </div>"""
        else:
            image_html = f"""     <div class="card-image-wrap no-image" data-cat="{category}">
       <span class="card-image-icon">AI</span>
       <span class="card-image-category">{category}</span>
     </div>"""

        html = f"""   <a class="article-card{featured_class}"
      data-category="{category}"
      href="{source_url}"
      target="_blank"
      rel="noopener">
{image_html}
     <div class="card-body">
       <div class="card-meta">
         <span class="card-category">{category}</span>
         <span class="card-date">{pub_date}</span>
       </div>
       <h3 class="card-title">{title}</h3>
       <p class="card-excerpt">{excerpt}</p>{reason_html}
       <div class="card-footer">
         <span class="card-source">{source_name}</span>
         <span class="card-link">記事を読む →</span>
       </div>
     </div>
   </a>"""
        parts.append(html)

    return "\n".join(parts)


def generate_archive_html(past_weeks):
    if not past_weeks:
        return '        <p style="color: var(--color-text-muted); padding: 40px 0; text-align: center;">アーカイブはまだありません。</p>'

    parts = []
    for week in past_weeks:
        label = escape(week.get("label", ""))
        articles = week.get("articles", [])
        count = len(articles)

        article_links = []
        for article in articles:
            cat = escape(article.get("category", ""))
            title = escape(article.get("title", ""))
            url = escape(article.get("source_url", "#"))

            link = f"""        <a class="archive-article-link" href="{url}" target="_blank" rel="noopener">
          <div class="archive-link-info">
            <span class="archive-link-cat">{cat}</span>
            <span class="archive-link-text">{title}</span>
          </div>
          <span class="archive-link-arrow">→</span>
        </a>"""
            article_links.append(link)

        links_html = "\n".join(article_links)

        html = f"""    <div class="archive-item">
      <div class="archive-trigger">
        <div class="archive-trigger-left">
          <span class="archive-week-label">{label}</span>
          <span class="archive-article-count">{count}件</span>
        </div>
        <span class="archive-chevron">↓</span>
      </div>
      <div class="archive-body">
        <div class="archive-body-inner">
{links_html}
        </div>
      </div>
    </div>"""
        parts.append(html)

    return "\n".join(parts)


def main():
    data = load_data()
    current_week = data["weeks"][0]
    past_weeks = data["weeks"][1:]

    articles_html = generate_articles_html(current_week.get("articles", []))
    archive_html = generate_archive_html(past_weeks)

    result = HTML_TEMPLATE
    result = result.replace("{{WEEK_LABEL}}", escape(current_week.get("label", "")))
    result = result.replace("{{HERO_TITLE}}", escape(current_week.get("hero_title", "")))
    result = result.replace("{{SUMMARY}}", escape(current_week.get("summary", "")))
    result = result.replace("{{ARTICLES_HTML}}", articles_html)
    result = result.replace("{{ARCHIVE_HTML}}", archive_html)

    with open(INDEX_HTML, "w", encoding="utf-8") as f:
        f.write(result)

    n = len(current_week.get("articles", []))
    print(f"Built index.html with {n} articles")


if __name__ == "__main__":
    main()

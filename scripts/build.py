"""
NSCo AI Weekly — Static HTML builder.
Reads data/news.json and rebuilds index.html with current content.
"""

import json
import re
import sys
from html import escape

from link_utils import normalize_http_url as normalize_source_url
from paths import INDEX_HTML, INDEX_HTML_TEMPLATE, NEWS_JSON


def load_html_template() -> str:
    if not INDEX_HTML_TEMPLATE.is_file():
        print(
            f"ERROR: HTML template missing: {INDEX_HTML_TEMPLATE}",
            file=sys.stderr,
        )
        sys.exit(1)
    return INDEX_HTML_TEMPLATE.read_text(encoding="utf-8")


def attr_escape_url(url: str) -> str:
    """Escape for double-quoted HTML attributes (incl. &)."""
    return escape(url, quote=True)


def safe_img_src_attr(raw) -> str:
    """Build a safe src attribute for teaser images (absolute or site-relative)."""
    if raw is None:
        return ""
    s = str(raw).strip()
    if not s:
        return ""
    if s.startswith("//"):
        s = "https:" + s
    if re.match(r"^https?://", s, re.IGNORECASE):
        return attr_escape_url(normalize_source_url(s))
    return escape(s, quote=True)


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
        source_url = attr_escape_url(normalize_source_url(article.get("source_url", "") or ""))
        pub_date = escape(article.get("published_date", ""))
        image_url = article.get("image_url", "")

        reason_html = ""
        if reason:
            reason_html = f'\n       <div class="card-reason"><span class="reason-label">Sønder01 Insight</span>{reason}</div>'

        if image_url:
            safe_img = safe_img_src_attr(image_url)
            image_html = f"""     <div class="card-image-wrap" data-cat="{category}">
       <img class="card-image" src="{safe_img}" alt="{title}" loading="lazy">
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
      rel="noopener noreferrer">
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
            url = attr_escape_url(normalize_source_url(article.get("source_url", "") or ""))

            link = f"""        <a class="archive-article-link" href="{url}" target="_blank" rel="noopener noreferrer">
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

    result = load_html_template()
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

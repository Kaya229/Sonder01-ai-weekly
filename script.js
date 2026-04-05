document.addEventListener('DOMContentLoaded', function () {

  // ─── THEME TOGGLE ───
  var lightOption = document.getElementById('theme-light');
  var darkOption = document.getElementById('theme-dark');

  function setTheme(theme) {
    if (theme === 'dark') {
      document.documentElement.setAttribute('data-theme', 'dark');
      if (darkOption) darkOption.classList.add('active');
      if (lightOption) lightOption.classList.remove('active');
    } else {
      document.documentElement.removeAttribute('data-theme');
      if (lightOption) lightOption.classList.add('active');
      if (darkOption) darkOption.classList.remove('active');
    }
    try { localStorage.setItem('nsco-theme', theme); } catch (e) {}
  }

  if (lightOption) {
    lightOption.addEventListener('click', function () { setTheme('light'); });
  }
  if (darkOption) {
    darkOption.addEventListener('click', function () { setTheme('dark'); });
  }

  var saved = null;
  try { saved = localStorage.getItem('nsco-theme'); } catch (e) {}
  if (saved === 'dark') {
    setTheme('dark');
  } else {
    setTheme('light');
  }

  // ─── STICKY HEADER ───
  var header = document.getElementById('site-header');
  var scrollThreshold = 60;

  function handleScroll() {
    if (window.scrollY > scrollThreshold) {
      header.classList.add('scrolled');
    } else {
      header.classList.remove('scrolled');
    }
  }

  window.addEventListener('scroll', handleScroll, { passive: true });
  handleScroll();

  // ─── FILTER BAR ───
  var filterButtons = document.querySelectorAll('.filter-btn');
  var articleCards = document.querySelectorAll('.article-card');

  filterButtons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      filterButtons.forEach(function (b) { b.classList.remove('active'); });
      btn.classList.add('active');

      var filter = btn.getAttribute('data-filter');

      articleCards.forEach(function (card) {
        if (filter === 'all' || card.getAttribute('data-category') === filter) {
          card.classList.remove('hidden');
        } else {
          card.classList.add('hidden');
        }
      });
    });
  });

  // ─── GRID / LIST TOGGLE ───
  var gridBtn = document.getElementById('grid-btn');
  var listBtn = document.getElementById('list-btn');
  var articlesGrid = document.getElementById('articles-grid');

  if (gridBtn && listBtn && articlesGrid) {
    gridBtn.addEventListener('click', function () {
      articlesGrid.classList.remove('list-view');
      gridBtn.classList.add('active');
      listBtn.classList.remove('active');
    });

    listBtn.addEventListener('click', function () {
      articlesGrid.classList.add('list-view');
      listBtn.classList.add('active');
      gridBtn.classList.remove('active');
    });
  }

  // ─── ARCHIVE ACCORDION ───
  var archiveTriggers = document.querySelectorAll('.archive-trigger');

  archiveTriggers.forEach(function (trigger) {
    trigger.addEventListener('click', function () {
      var parentItem = trigger.closest('.archive-item');
      var isOpen = parentItem.classList.contains('open');

      document.querySelectorAll('.archive-item.open').forEach(function (item) {
        item.classList.remove('open');
      });

      if (!isOpen) {
        parentItem.classList.add('open');
      }
    });
  });

});

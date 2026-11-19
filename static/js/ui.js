/* Minimal shared UI behavior: accessible mobile admin navigation and submission feedback. */
document.addEventListener('DOMContentLoaded', function () {
  var button = document.querySelector('[data-ys-sidebar-toggle]');
  var sidebar = document.querySelector('.sidebar');
  function setSidebar(open) {
    if (!button || !sidebar) return;
    sidebar.classList.toggle('ys-open', open);
    button.setAttribute('aria-expanded', String(open));
  }
  if (button && sidebar) {
    button.addEventListener('click', function () { setSidebar(!sidebar.classList.contains('ys-open')); });
    sidebar.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () { if (window.matchMedia('(max-width: 991.98px)').matches) setSidebar(false); });
    });
    document.addEventListener('keydown', function (event) { if (event.key === 'Escape') setSidebar(false); });
  }
  document.querySelectorAll('form[data-ys-submit-feedback]').forEach(function (form) {
    form.addEventListener('submit', function () {
      var submit = form.querySelector('[type="submit"]');
      if (submit && form.checkValidity()) { submit.classList.add('is-loading'); submit.setAttribute('aria-busy', 'true'); }
    });
  });
});

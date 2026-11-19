(function () {
  'use strict';
  function initialiseAssistant() {
    var root = document.querySelector('.ys-assistant');
    if (!root) return;
    var toggle = root.querySelector('[data-ys-assistant-toggle]');
    var close = root.querySelector('[data-ys-assistant-close]');
    var panel = root.querySelector('.ys-assistant-panel');
    var form = root.querySelector('[data-ys-assistant-form]');
    var input = root.querySelector('input[name="message"]');
    var log = root.querySelector('[data-ys-assistant-log]');

    function setOpen(open) {
      panel.hidden = !open;
      toggle.setAttribute('aria-expanded', String(open));
      if (open) input.focus();
    }
    function message(text, kind) {
      var item = document.createElement('div');
      item.className = 'ys-assistant-message ys-assistant-' + kind;
      item.textContent = text;
      log.appendChild(item);
      log.scrollTop = log.scrollHeight;
      return item;
    }
    function loadingMessage() {
      var item = document.createElement('div');
      item.className = 'ys-assistant-message ys-assistant-bot ys-assistant-pending';
      item.setAttribute('aria-label', 'Saarthi AI is checking current information');
      item.innerHTML = '<span class="ys-assistant-loader" aria-hidden="true"><span class="ys-assistant-loader-road"></span><span class="ys-assistant-loader-bus"><i class="bi bi-bus-front-fill"></i><b></b><b></b></span></span><span>Checking current information…</span>';
      log.appendChild(item);
      log.scrollTop = log.scrollHeight;
      return item;
    }
    function result(data) {
      message(data.answer || 'I could not find an answer for that request.', 'bot');
      (data.items || []).forEach(function (entry) {
        var card = document.createElement('div');
        card.className = 'ys-assistant-result';
        var title = document.createElement('strong'); title.textContent = entry.title || 'Transport service';
        var detail = document.createElement('span'); detail.textContent = entry.detail || '';
        card.append(title, detail); log.appendChild(card);
      });
      (data.links || []).forEach(function (entry) {
        if (!entry.url || entry.url.charAt(0) !== '/') return;
        var link = document.createElement('a'); link.className = 'ys-assistant-link'; link.href = entry.url; link.textContent = entry.label || 'Open related page';
        log.appendChild(link);
      });
      log.scrollTop = log.scrollHeight;
    }
    async function ask(question) {
      var value = (question || '').trim();
      if (!value) return;
      setOpen(true); message(value, 'user'); input.value = '';
      var pending = loadingMessage();
      try {
        var response = await fetch('/api/assistant/query', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({message: value})});
        var data = await response.json();
        pending.remove();
        if (!response.ok) throw new Error(data.error || 'The assistant could not respond.');
        result(data);
      } catch (error) {
        pending.remove();
        message(error.message || 'The assistant is unavailable. Please try the timetable search.', 'bot');
      }
    }
    toggle.addEventListener('click', function () { setOpen(panel.hidden); });
    close.addEventListener('click', function () { setOpen(false); });
    form.addEventListener('submit', function (event) { event.preventDefault(); ask(input.value); });
    root.querySelectorAll('[data-ys-assistant-prompt]').forEach(function (button) { button.addEventListener('click', function () { ask(button.getAttribute('data-ys-assistant-prompt')); }); });
    document.addEventListener('keydown', function (event) { if (event.key === 'Escape' && !panel.hidden) setOpen(false); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialiseAssistant); else initialiseAssistant();
}());

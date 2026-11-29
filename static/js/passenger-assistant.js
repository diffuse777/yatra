(function () {
  'use strict';

  var WELCOME = "Hello! I'm SAARTHI AI. I can help you compare transport options, find better routes, understand crowd conditions and explore destinations.";
  var STORAGE_KEY = 'yatra-saarthi-ai-history-v2';

  function initialiseAssistant() {
    var roots = document.querySelectorAll('.ys-assistant');
    roots.forEach(function (widget, index) { if (index > 0) widget.remove(); });
    var root = roots[0];
    if (!root || root.dataset.initialised === 'true') return;
    root.dataset.initialised = 'true';
    var toggles = document.querySelectorAll('[data-ys-assistant-toggle]');
    var closeButton = root.querySelector('[data-ys-assistant-close]');
    var clearButton = root.querySelector('[data-ys-assistant-clear]');
    var panel = root.querySelector('.ys-assistant-panel');
    var form = root.querySelector('[data-ys-assistant-form]');
    var submitButton = form.querySelector('button[type="submit"]');
    var input = root.querySelector('input[name="message"]');
    var log = root.querySelector('[data-ys-assistant-log]');
    var busy = false;
    var history = [];

    try { history = JSON.parse(sessionStorage.getItem(STORAGE_KEY) || '[]'); } catch (_) { history = []; }

    function saveHistory() {
      try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify(history.slice(-24))); } catch (_) { /* storage is optional */ }
    }

    function setOpen(open) {
      panel.hidden = !open;
      toggles.forEach(function (toggle) {
        toggle.setAttribute('aria-expanded', String(open));
        toggle.hidden = open;
      });
      if (open) { input.focus(); log.scrollTop = log.scrollHeight; }
      else if (toggles[0]) toggles[0].focus();
    }

    function addMessage(text, kind, persist) {
      var item = document.createElement('div');
      item.className = 'ys-assistant-message ys-assistant-' + kind;
      item.textContent = text;
      log.appendChild(item);
      if (persist !== false) { history.push({ type: 'message', kind: kind, text: text }); saveHistory(); }
      log.scrollTop = log.scrollHeight;
      return item;
    }

    function addLoading() {
      var item = document.createElement('div');
      item.className = 'ys-assistant-message ys-assistant-bot ys-assistant-pending';
      item.setAttribute('aria-label', 'SAARTHI AI is checking current information');
      var dots = document.createElement('span'); dots.className = 'ys-saarthi-thinking'; dots.setAttribute('aria-hidden', 'true');
      for (var i = 0; i < 3; i += 1) dots.appendChild(document.createElement('b'));
      var label = document.createElement('span'); label.textContent = 'Checking verified travel information…';
      item.append(dots, label); log.appendChild(item); log.scrollTop = log.scrollHeight;
      return item;
    }

    function addCard(entry, persist) {
      var card = document.createElement('article'); card.className = 'ys-assistant-result';
      var head = document.createElement('div'); head.className = 'ys-assistant-result-head';
      var title = document.createElement('strong'); title.textContent = entry.title || 'Travel option';
      head.appendChild(title);
      if (entry.category) { var badge = document.createElement('span'); badge.textContent = entry.category; head.appendChild(badge); }
      card.appendChild(head);
      if (entry.detail) { var detail = document.createElement('p'); detail.textContent = entry.detail; card.appendChild(detail); }
      (entry.fields || []).forEach(function (field) {
        var row = document.createElement('div'); row.className = 'ys-assistant-result-row';
        var label = document.createElement('span'); label.textContent = field.label || 'Detail';
        var value = document.createElement('b'); value.textContent = field.value == null ? 'Unavailable' : String(field.value);
        row.append(label, value); card.appendChild(row);
      });
      log.appendChild(card);
      if (persist !== false) { history.push({ type: 'card', entry: entry }); saveHistory(); }
    }

    function addLink(entry, persist) {
      if (!entry.url || entry.url.charAt(0) !== '/' || entry.url.indexOf('/admin') === 0) return;
      var link = document.createElement('a'); link.className = 'ys-assistant-link'; link.href = entry.url;
      link.textContent = entry.label || 'Open related passenger page';
      var icon = document.createElement('i'); icon.className = 'bi bi-arrow-up-right'; link.appendChild(icon); log.appendChild(link);
      if (persist !== false) { history.push({ type: 'link', entry: entry }); saveHistory(); }
    }

    function renderResponse(data, persist) {
      addMessage(data.answer || 'I could not find verified information for that request.', 'bot', persist);
      (data.items || []).forEach(function (entry) { addCard(entry, persist); });
      (data.links || []).forEach(function (entry) { addLink(entry, persist); });
      log.scrollTop = log.scrollHeight;
    }

    function restoreHistory() {
      log.textContent = '';
      if (!history.length) { addMessage(WELCOME, 'bot', false); return; }
      history.forEach(function (entry) {
        if (entry.type === 'message') addMessage(entry.text, entry.kind, false);
        else if (entry.type === 'card') addCard(entry.entry || {}, false);
        else if (entry.type === 'link') addLink(entry.entry || {}, false);
      });
    }

    function addRetry(question, errorText) {
      var box = document.createElement('div'); box.className = 'ys-assistant-error';
      var text = document.createElement('span'); text.textContent = errorText;
      var retry = document.createElement('button'); retry.type = 'button'; retry.textContent = 'Retry';
      retry.addEventListener('click', function () { box.remove(); ask(question, false); });
      box.append(text, retry); log.appendChild(box); log.scrollTop = log.scrollHeight;
    }

    function weatherCity(question) {
      var match = question.match(/\b(?:weather|forecast|temperature|humidity|wind|rainfall)\s*(?:of|in|for|at)?\s+([a-z][a-z\s.-]{1,80}?)(?:\?|$)/i);
      if (!match) match = question.match(/\b([a-z][a-z\s.-]{1,80}?)\s+(?:weather|forecast|temperature)(?:\?|$)/i);
      if (!match) return null;
      var city = match[1].replace(/\b(?:today|now|currently)\b/gi, '').trim().replace(/[.-]+$/, '');
      var aliases = {bangalore: 'Bengaluru', madras: 'Chennai', bombay: 'Mumbai', calcutta: 'Kolkata', trivandrum: 'Thiruvananthapuram'};
      if (aliases[city.toLowerCase()]) return aliases[city.toLowerCase()];
      return city.replace(/\b\w/g, function (letter) { return letter.toUpperCase(); });
    }

    function weatherResponse(data, city) {
      var weather = data.weather || {};
      var description = weather.description || 'Current conditions';
      var source = weather.source || 'weather provider';
      if (data.status !== 'ok' || !data.weather || source === 'demo' || /demo|unavailable/i.test(description)) {
        return {
          answer: 'Live weather information for ' + city + ' is unavailable right now. I will not display simulated conditions as live weather.',
          intent: 'weather_unavailable', items: [], links: [{label: 'Open weather updates', url: '/weather?city=' + encodeURIComponent(city)}]
        };
      }
      var details = [];
      if (weather.temperature != null) details.push(weather.temperature + '°C');
      if (description) details.push(description);
      if (weather.humidity != null) details.push('Humidity ' + weather.humidity + '%');
      if (weather.wind_speed != null) details.push('Wind ' + weather.wind_speed + ' km/h');
      return {
        intent: 'weather_current',
        answer: 'Current weather for ' + (data.city || city) + ': ' + details.join(' · ') + '.',
        items: [{title: 'Weather in ' + (data.city || city), category: 'Current weather', fields: [
          {label: 'Condition', value: description},
          {label: 'Temperature', value: weather.temperature == null ? 'Unavailable' : weather.temperature + '°C'},
          {label: 'Feels like', value: weather.feels_like == null ? 'Unavailable' : weather.feels_like + '°C'},
          {label: 'Humidity', value: weather.humidity == null ? 'Unavailable' : weather.humidity + '%'},
          {label: 'Wind', value: weather.wind_speed == null ? 'Unavailable' : weather.wind_speed + ' km/h'}
        ]}],
        links: [{label: 'Open ' + (data.city || city) + ' weather details', url: '/weather?city=' + encodeURIComponent(data.city || city)}]
      };
    }

    async function ask(question, showUser) {
      var value = (question || '').trim();
      if (!value || busy) return;
      busy = true; submitButton.disabled = true; input.disabled = true; setOpen(true);
      if (showUser !== false) addMessage(value, 'user', true);
      input.value = '';
      var pending = addLoading();
      var controller = new AbortController();
      var timeout = window.setTimeout(function () { controller.abort(); }, 15000);
      try {
        var city = weatherCity(value);
        if (city) {
          var weatherRequest = await fetch('/api/weather?city=' + encodeURIComponent(city), {signal: controller.signal});
          var weatherData = await weatherRequest.json();
          pending.remove();
          if (!weatherRequest.ok) throw new Error(weatherData.error || 'Weather information is unavailable.');
          renderResponse(weatherResponse(weatherData, city), true);
          return;
        }
        var response = await fetch('/api/assistant/query', {
          method: 'POST', headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({message: value}), signal: controller.signal
        });
        var data = await response.json();
        pending.remove();
        if (!response.ok) throw new Error(data.error || 'SAARTHI AI could not respond.');
        renderResponse(data, true);
      } catch (error) {
        pending.remove();
        addRetry(value, error.name === 'AbortError' ? 'The request took too long.' : (error.message || 'SAARTHI AI is temporarily unavailable.'));
      } finally {
        window.clearTimeout(timeout); busy = false; submitButton.disabled = false; input.disabled = false; input.focus();
      }
    }

    toggles.forEach(function (toggle) { toggle.addEventListener('click', function () { setOpen(panel.hidden); }); });
    closeButton.addEventListener('click', function () { setOpen(false); });
    clearButton.addEventListener('click', async function () {
      history = []; saveHistory(); restoreHistory();
      try { await fetch('/api/assistant/query', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({action: 'clear'})}); } catch (_) { /* local clear still succeeds */ }
      input.focus();
    });
    form.addEventListener('submit', function (event) { event.preventDefault(); ask(input.value, true); });
    root.querySelectorAll('[data-ys-assistant-prompt]').forEach(function (button) {
      button.addEventListener('click', function () { ask(button.getAttribute('data-ys-assistant-prompt'), true); });
    });
    document.addEventListener('keydown', function (event) { if (event.key === 'Escape' && !panel.hidden) setOpen(false); });
    restoreHistory();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initialiseAssistant);
  else initialiseAssistant();
}());

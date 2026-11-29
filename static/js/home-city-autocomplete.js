(function () {
  'use strict';

  const cities = Array.from(new Set((window.YATRA_CITY_SUGGESTIONS || [])
    .filter((city) => typeof city === 'string' && city.trim())
    .map((city) => city.trim())))
    .sort((a, b) => a.localeCompare(b));

  function close(input, menu) {
    menu.replaceChildren();
    menu.classList.remove('is-open');
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
  }

  function wire(inputId, menuId) {
    const input = document.getElementById(inputId);
    const menu = document.getElementById(menuId);
    if (!input || !menu) return;
    let active = -1;

    function options() { return Array.from(menu.querySelectorAll('[role="option"]')); }
    function choose(value) { input.value = value; close(input, menu); input.focus(); }
    function select(index) {
      const items = options();
      items.forEach((item, itemIndex) => item.classList.toggle('is-active', itemIndex === index));
      active = index;
      if (items[index]) {
        input.setAttribute('aria-activedescendant', items[index].id);
        items[index].scrollIntoView({ block: 'nearest' });
      }
    }
    function show() {
      const typed = input.value.trim().toLocaleLowerCase();
      active = -1;
      if (typed.length < 3) return close(input, menu);
      const matches = cities.filter((city) => city.toLocaleLowerCase().includes(typed)).slice(0, 8);
      menu.replaceChildren();
      if (!matches.length) {
        const empty = document.createElement('span');
        empty.className = 'ah-city-empty';
        empty.textContent = 'No matching locations found';
        menu.append(empty);
      } else {
        matches.forEach((city, index) => {
          const option = document.createElement('button');
          option.type = 'button';
          option.id = `${inputId}-option-${index}`;
          option.className = 'ah-city-option';
          option.setAttribute('role', 'option');
          option.setAttribute('aria-selected', 'false');
          option.textContent = city;
          option.addEventListener('mousedown', (event) => event.preventDefault());
          option.addEventListener('click', () => choose(city));
          menu.append(option);
        });
      }
      menu.classList.add('is-open');
      input.setAttribute('aria-expanded', 'true');
    }

    input.addEventListener('input', show);
    input.addEventListener('keydown', (event) => {
      const items = options();
      if (event.key === 'Escape') return close(input, menu);
      if (!items.length) return;
      if (event.key === 'ArrowDown') { event.preventDefault(); select(Math.min(active + 1, items.length - 1)); }
      if (event.key === 'ArrowUp') { event.preventDefault(); select(Math.max(active - 1, 0)); }
      if (event.key === 'Enter' && active >= 0) { event.preventDefault(); choose(items[active].textContent); }
    });
    input.addEventListener('blur', () => setTimeout(() => close(input, menu), 120));
  }

  wire('origin', 'origin-suggestions');
  wire('destination', 'destination-suggestions');
}());

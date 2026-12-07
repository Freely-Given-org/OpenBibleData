// SPDX-FileCopyrightText: © 2026 Robert Hunt <Freely.Given.org+OBD@gmail.com>
// SPDX-License-Identifier: CC0-1.0
//
// readingPlan.js
//
// Script for the OBD pln/My.htm page: lets the reader choose one of the reading plans
//   and a start, saves that in their browser's localStorage, and then shows each day's readings.
// The plan data files ({plan}Plan.js) are made by createPlanPages.py.
//
// CHANGELOG:
//   2026-12-08 First version.

(function () {
  'use strict';

  const NUM_DAYS = 365;
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'];
  const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const WORDS_PER_MINUTE = 200;

  const container = document.getElementById('myPlan');
  if (!container) return;
  const plans = JSON.parse(container.dataset.plans);
  const storageKey = container.dataset.storageKey;
  const todayBox = document.getElementById('planToday');
  const settings = document.getElementById('planSettings');
  const form = document.getElementById('planForm');
  const startDateInput = document.getElementById('planStartDate');
  let viewedDay = null; // The day number being shown (can differ from today's day)

  // Dates are handled as local calendar days (in UTC milliseconds) to avoid daylight saving problems
  function dayValue(date) { return Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()); }
  function todayValue() { return dayValue(new Date()); }
  function isoDate(value) { return new Date(value).toISOString().slice(0, 10); }
  function parseIsoDate(text) {
    const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text || '');
    return match ? Date.UTC(+match[1], +match[2] - 1, +match[3]) : null;
  }
  function dateText(value) { // Always day-month-year, e.g., 'Tuesday 8 December 2026'
    const date = new Date(value);
    return `${WEEKDAYS[date.getUTCDay()]} ${date.getUTCDate()} ${MONTHS[date.getUTCMonth()]} ${date.getUTCFullYear()}`;
  }

  function loadSettings() {
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (saved && plans[saved.plan] && (saved.mode === 'calendar' ||
          (saved.mode === 'start' && parseIsoDate(saved.start) !== null))) {
        if (!Array.isArray(saved.done)) saved.done = [];
        return saved;
      }
    } catch (err) { /* No (usable) saved choice */ }
    return null;
  }
  function saveSettings(saved) {
    try { localStorage.setItem(storageKey, JSON.stringify(saved)); }
    catch (err) { alert('Sorry, your browser didn’t let us save your choice.'); }
  }

  // Returns the plan day number for the given date (which might be < 1 or > NUM_DAYS when starting from a date)
  function dayForDate(saved, value) {
    if (saved.mode === 'calendar') {
      const date = new Date(value);
      const year = date.getUTCFullYear();
      let day = Math.round((value - Date.UTC(year, 0, 1)) / 86400000) + 1;
      const isLeapYear = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
      if (isLeapYear && day >= 60) day -= 1; // 29 February repeats 28 February
      return day;
    }
    return Math.round((value - parseIsoDate(saved.start)) / 86400000) + 1;
  }
  function dateForDay(saved, day) { // The (first) date for a plan day, from today's point of view
    if (saved.mode === 'calendar') {
      const year = new Date(todayValue()).getUTCFullYear();
      const isLeapYear = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
      return Date.UTC(year, 0, 1) + (day - 1 + (isLeapYear && day >= 60 ? 1 : 0)) * 86400000;
    }
    return parseIsoDate(saved.start) + (day - 1) * 86400000;
  }

  // The plan data file is only loaded once a plan is chosen
  function loadPlanData(planKey, callback) {
    if (window.OBD_READING_PLANS && window.OBD_READING_PLANS[planKey]) { callback(); return; }
    const script = document.createElement('script');
    script.src = plans[planKey].src;
    script.onload = callback;
    script.onerror = function () {
      todayBox.hidden = false;
      todayBox.textContent = 'Sorry, the reading plan data couldn’t be loaded.';
    };
    document.head.appendChild(script);
  }

  function element(tagName, className, text) {
    const newElement = document.createElement(tagName);
    if (className) newElement.className = className;
    if (text !== undefined) newElement.textContent = text;
    return newElement;
  }
  function link(text, href) {
    if (!href) return document.createTextNode(text);
    const anchor = element('a', '', text);
    anchor.href = href;
    return anchor;
  }
  function button(text, onClick) {
    const newButton = element('button', '', text);
    newButton.type = 'button';
    newButton.addEventListener('click', onClick);
    return newButton;
  }

  function readingElement(reading) {
    const [track, referenceText, href, sections] = reading;
    const paragraph = element('p', 'plnRdg');
    if (track) { paragraph.appendChild(element('span', 'plnTrk', track)); paragraph.append(' '); }
    const bold = element('b');
    bold.appendChild(link(referenceText, href));
    paragraph.appendChild(bold);
    if (sections.length) {
      const span = element('span', 'plnSecs');
      sections.forEach(function ([heading, sectionHref, partFlag], index) {
        if (index) span.append(' · ');
        span.appendChild(link(heading, sectionHref));
        if (partFlag) { span.append(' '); span.appendChild(element('small', '', '(part)')); }
      });
      paragraph.append(' ');
      paragraph.appendChild(span);
    }
    return paragraph;
  }

  function show() {
    const saved = loadSettings();
    todayBox.replaceChildren();
    if (!saved) {
      todayBox.hidden = true;
      settings.open = true;
      return;
    }
    settings.open = false;
    loadPlanData(saved.plan, function () { showDay(saved); });
  }

  function showDay(saved) {
    const days = window.OBD_READING_PLANS[saved.plan];
    const today = todayValue();
    const todayDay = dayForDate(saved, today);
    if (viewedDay === null) viewedDay = Math.min(Math.max(todayDay, 1), NUM_DAYS);
    const plan = plans[saved.plan];
    todayBox.replaceChildren();
    todayBox.hidden = false;

    const heading = element('h2', 'plnHeading');
    heading.appendChild(link(plan.title, plan.page));
    todayBox.appendChild(heading);

    if (saved.mode === 'start' && todayDay < 1)
      todayBox.appendChild(element('p', 'plnStatus', `Your plan starts on ${dateText(parseIsoDate(saved.start))}.`));
    else if (saved.mode === 'start' && todayDay > NUM_DAYS) {
      const finished = element('p', 'plnStatus', `You finished this plan on ${dateText(dateForDay(saved, NUM_DAYS))}. `);
      finished.appendChild(button('Start again today', function () {
        saved.start = isoDate(today);
        saved.done = [];
        saveSettings(saved);
        viewedDay = null;
        show();
      }));
      todayBox.appendChild(finished);
    }

    const dayHeading = element('h3', 'plnDayHeading');
    dayHeading.appendChild(link(`Day ${viewedDay}`, `${plan.page}#D${viewedDay}`));
    const isToday = viewedDay === todayDay;
    dayHeading.append(isToday ? ` (today, ${dateText(today)})` : ` (${dateText(dateForDay(saved, viewedDay))})`);
    todayBox.appendChild(dayHeading);

    const readings = days[viewedDay - 1];
    readings.forEach(function (reading) { todayBox.appendChild(readingElement(reading)); });
    const words = readings.reduce(function (total, reading) { return total + reading[4]; }, 0);
    const minutes = Math.max(1, Math.round(words / WORDS_PER_MINUTE));
    todayBox.appendChild(element('p', 'plnWords', `${words.toLocaleString()} words (about ${minutes} minute${minutes === 1 ? '' : 's'})`));

    const doneLabel = element('label', 'plnDone');
    const doneBox = element('input');
    doneBox.type = 'checkbox';
    doneBox.checked = saved.done.includes(viewedDay);
    doneBox.addEventListener('change', function () {
      saved.done = saved.done.filter(function (day) { return day !== viewedDay; });
      if (doneBox.checked) saved.done.push(viewedDay);
      saved.done.sort(function (a, b) { return a - b; });
      saveSettings(saved);
      showDay(saved);
    });
    doneLabel.appendChild(doneBox);
    doneLabel.append(` I’ve read day ${viewedDay}`);
    if (saved.done.length) doneLabel.append(` (${saved.done.length} of ${NUM_DAYS} days read)`);
    todayBox.appendChild(doneLabel);

    const navigation = element('p', 'plnNav');
    const previousButton = button('◄ Previous day', function () { viewedDay -= 1; showDay(saved); });
    previousButton.disabled = viewedDay <= 1;
    navigation.appendChild(previousButton);
    navigation.append(' ');
    if (!isToday && todayDay >= 1 && todayDay <= NUM_DAYS) {
      navigation.appendChild(button('Today', function () { viewedDay = todayDay; showDay(saved); }));
      navigation.append(' ');
    }
    const nextButton = button('Next day ►', function () { viewedDay += 1; showDay(saved); });
    nextButton.disabled = viewedDay >= NUM_DAYS;
    navigation.appendChild(nextButton);
    todayBox.appendChild(navigation);
  }

  // Set the form to the saved (or default) choice
  function fillForm() {
    const saved = loadSettings();
    startDateInput.value = saved && saved.mode === 'start' ? saved.start : isoDate(todayValue());
    form.querySelectorAll('input[name="plan"]').forEach(function (input) {
      input.checked = saved ? input.value === saved.plan : input.value === Object.keys(plans)[0];
    });
    form.querySelectorAll('input[name="mode"]').forEach(function (input) {
      input.checked = input.value === (saved ? saved.mode : 'start');
    });
  }

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    const planInput = form.querySelector('input[name="plan"]:checked');
    const modeInput = form.querySelector('input[name="mode"]:checked');
    if (!planInput || !modeInput) return;
    const previous = loadSettings();
    const saved = {plan: planInput.value, mode: modeInput.value,
      start: parseIsoDate(startDateInput.value) !== null ? startDateInput.value : isoDate(todayValue()),
      // Keep the days marked as read if it's still the same plan
      done: previous && previous.plan === planInput.value ? previous.done : []};
    saveSettings(saved);
    viewedDay = null;
    show();
    todayBox.scrollIntoView({block: 'nearest'});
  });
  startDateInput.addEventListener('input', function () {
    form.querySelector('input[name="mode"][value="start"]').checked = true;
  });
  document.getElementById('planForget').addEventListener('click', function () {
    if (!confirm('Forget your reading plan choice (and the days you’ve marked as read) in this browser?')) return;
    try { localStorage.removeItem(storageKey); } catch (err) { /* Nothing to forget */ }
    viewedDay = null;
    fillForm();
    show();
  });
  settings.addEventListener('toggle', function () { if (settings.open) fillForm(); });

  fillForm();
  show();
})();

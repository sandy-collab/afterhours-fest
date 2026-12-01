// Edit the date, event details, and schedule in this file to make the fest your own.
const festDate = new Date('2027-02-19T09:00:00+05:30');

const schedule = [
  [
    ['10:00 AM', 'Campus wakes up', 'Main Quad · Come as you are'],
    ['12:00 PM', 'Make It / Break It', 'Art Room · Drop in anytime'],
    ['03:30 PM', 'Lights, Campus, Action', 'Auditorium · Doors at 3'],
    ['07:00 PM', 'Battle of the Bands', 'Main Stage · Bring your voice'],
  ],
  [
    ['09:30 AM', 'Campus Field Day', 'Sports Ground · Team up here'],
    ['12:30 PM', 'Midnight Canteen (early!)', 'Canteen Courtyard · Come hungry'],
    ['04:00 PM', 'Make It / Break It', 'Art Room · Drop in anytime'],
    ['08:00 PM', 'After Dark', 'Main Stage · One last song?'],
  ],
  [
    ['10:00 AM', 'Campus Field Day', 'Sports Ground · Final rounds'],
    ['01:00 PM', 'Lights, Campus, Action', 'Auditorium · Audience picks'],
    ['04:30 PM', 'Battle of the Bands', 'Main Stage · Encore set'],
    ['07:00 PM', 'After Dark', 'Main Stage · See you next year'],
  ],
];

const scheduleList = document.querySelector('#schedule-list');
function renderSchedule(day) {
  scheduleList.innerHTML = schedule[day].map(([time, title, place]) => `
    <div class="schedule-row"><span class="schedule-time">${time}</span><span class="schedule-title">${title}</span><span class="schedule-place">${place}</span></div>
  `).join('');
}
renderSchedule(0);

document.querySelectorAll('.day-tab').forEach((tab) => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.day-tab').forEach((button) => {
      const active = button === tab;
      button.classList.toggle('active', active);
      button.setAttribute('aria-selected', String(active));
    });
    renderSchedule(Number(tab.dataset.day));
  });
});

document.querySelectorAll('.filter').forEach((filter) => {
  filter.addEventListener('click', () => {
    document.querySelectorAll('.filter').forEach((button) => button.classList.toggle('active', button === filter));
    document.querySelectorAll('.event-card').forEach((card) => {
      card.classList.toggle('hidden', filter.dataset.filter !== 'all' && card.dataset.category !== filter.dataset.filter);
    });
  });
});

const themeToggle = document.querySelector('.theme-toggle');
const savedTheme = localStorage.getItem('afterhours-theme');
if (savedTheme === 'dark') document.body.classList.add('dark');
function updateThemeButton() {
  const dark = document.body.classList.contains('dark');
  themeToggle.querySelector('.theme-icon').textContent = dark ? '☼' : '◐';
  themeToggle.querySelector('.theme-label').textContent = dark ? 'DARK' : 'LIGHT';
  themeToggle.setAttribute('aria-label', `Switch to ${dark ? 'light' : 'dark'} mode`);
  document.querySelector('meta[name="theme-color"]').content = dark ? '#171717' : '#f5f4ef';
}
updateThemeButton();
themeToggle.addEventListener('click', () => {
  document.body.classList.toggle('dark');
  localStorage.setItem('afterhours-theme', document.body.classList.contains('dark') ? 'dark' : 'light');
  updateThemeButton();
});

const menuToggle = document.querySelector('.menu-toggle');
const nav = document.querySelector('.nav');
menuToggle.addEventListener('click', () => {
  const open = nav.classList.toggle('open');
  menuToggle.setAttribute('aria-expanded', String(open));
  menuToggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
});
nav.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
  nav.classList.remove('open');
  menuToggle.setAttribute('aria-expanded', 'false');
}));

const dbStatus = document.querySelector('#db-status');
const submittedEvents = document.querySelector('#submitted-events');
const eventForm = document.querySelector('#event-form');
const formMessage = document.querySelector('#form-message');
const collegeFilter = document.querySelector('#college-filter');
const authForm = document.querySelector('#auth-form');
const authStatus = document.querySelector('#auth-status');
const authMessage = document.querySelector('#auth-message');
const authTrigger = document.querySelector('#auth-trigger');
const logoutButton = document.querySelector('#logout-button');
const displayNameField = document.querySelector('#display-name-field');
const eventUpload = document.querySelector('#event-upload');
const myRegistrations = document.querySelector('#my-registrations');
const registrationList = document.querySelector('#registration-list');
let communityEvents = [];
let signedInUser = null;
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
const localDate = (isoDate) => new Date(`${isoDate}T12:00:00`).toLocaleDateString(undefined, {
  weekday: 'short', month: 'short', day: 'numeric', year: 'numeric',
});
function renderSubmittedEvents(events) {
  submittedEvents.replaceChildren();
  if (events.length === 0) {
    const empty = document.createElement('p');
    empty.className = 'empty-events';
    empty.textContent = communityEvents.length ? 'No matching events yet.' : 'No community events yet. Be the first to add one!';
    submittedEvents.append(empty);
    return;
  }
  events.forEach((event) => {
    const card = document.createElement('article');
    card.className = 'submitted-card';
    const date = document.createElement('span');
    date.className = 'submitted-date';
    const endDate = event.event_end_date || event.event_date;
    const dateRange = endDate !== event.event_date ? `${localDate(event.event_date)} — ${localDate(endDate)}` : localDate(event.event_date);
    date.textContent = `${dateRange}${event.event_time ? ` · ${event.event_time}` : ''}`;
    const title = document.createElement('h4');
    title.textContent = event.title;
    const college = document.createElement('span');
    college.className = 'submitted-college';
    college.textContent = `${event.college} · ${event.country}`;
    const description = document.createElement('p');
    description.textContent = event.description || 'Come along and be part of it.';
    const meta = document.createElement('div');
    meta.className = 'submitted-meta';
    const venue = document.createElement('span');
    venue.textContent = [event.city, event.venue].filter(Boolean).join(' · ') || event.country;
    const category = document.createElement('span');
    category.textContent = event.category.toUpperCase();
    meta.append(venue, category);
    card.append(date, title, college, description, meta);
    if (event.posted_by) {
      const poster = document.createElement('span');
      poster.className = 'event-poster';
      poster.textContent = `POSTED BY ${event.posted_by}`;
      card.append(poster);
    }
    if (event.source_url && event.source_url.startsWith('https://')) {
      const source = document.createElement('a');
      source.className = 'submitted-source';
      source.href = event.source_url;
      source.target = '_blank';
      source.rel = 'noopener noreferrer';
      source.textContent = 'OFFICIAL EVENT INFO ↗';
      card.append(source);
    }
    const register = document.createElement('button');
    register.className = 'register-event';
    register.type = 'button';
    register.dataset.eventId = event.id;
    register.textContent = event.registered_by_me ? `REGISTERED ✓ · ${event.registration_count}` : `REGISTER · ${event.registration_count} GOING`;
    register.disabled = Boolean(event.registered_by_me);
    card.append(register);
    submittedEvents.append(card);
  });
}
async function loadSubmittedEvents() {
  try {
    const response = await fetch('/api/events');
    if (!response.ok) throw new Error('Database unavailable');
    const events = await response.json();
    communityEvents = events;
    applyCollegeFilter();
    renderMyRegistrations(events.filter((event) => event.registered_by_me));
    dbStatus.classList.remove('error');
    dbStatus.classList.add('connected');
    dbStatus.lastChild.textContent = ' DATABASE CONNECTED';
  } catch {
    dbStatus.classList.remove('connected');
    dbStatus.classList.add('error');
    dbStatus.lastChild.textContent = ' START SERVER TO CONNECT';
  }
}
function renderMyRegistrations(events) {
  myRegistrations.hidden = !signedInUser;
  registrationList.replaceChildren();
  if (!signedInUser) return;
  if (!events.length) {
    const empty = document.createElement('span');
    empty.textContent = 'No registrations yet — pick a fest above.';
    registrationList.append(empty);
    return;
  }
  events.forEach((event) => {
    const item = document.createElement('span');
    item.textContent = `${event.title} · ${[event.city, event.venue, event.country].filter(Boolean).join(', ')}`;
    registrationList.append(item);
  });
}
submittedEvents.addEventListener('click', async (click) => {
  const button = click.target.closest('.register-event');
  if (!button || button.disabled) return;
  if (!signedInUser) {
    authForm.hidden = false;
    authForm.elements.email.focus();
    authStatus.textContent = 'Log in to save your place and the event location.';
    return;
  }
  const wantsNotification = 'Notification' in window && Notification.permission !== 'denied';
  if (wantsNotification && Notification.permission === 'default') {
    try { await Notification.requestPermission(); } catch { /* Registration can still be saved without notifications. */ }
  }
  button.disabled = true;
  button.textContent = 'SAVING…';
  try {
    const response = await fetch(`/api/events/${button.dataset.eventId}/register`, {
      method: 'POST', credentials: 'same-origin',
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not register.');
    if ('Notification' in window && Notification.permission === 'granted') {
      const location = [result.event.city, result.event.venue, result.event.country].filter(Boolean).join(' · ');
      const notice = { body: `You're registered for ${result.event.title}. Location: ${location || result.event.college}`, tag: `fest-${result.event.id}` };
      try {
        const sw = await navigator.serviceWorker?.ready;
        if (sw) await sw.showNotification('Registration confirmed', notice);
        else new Notification('Registration confirmed', notice);
      } catch { /* Keep the on-page registration even if the OS blocks notification display. */ }
    }
    await loadSubmittedEvents();
  } catch (error) {
    button.disabled = false;
    button.textContent = error.message;
  }
});
function applyCollegeFilter() {
  const query = collegeFilter.value.trim().toLocaleLowerCase();
  renderSubmittedEvents(query
    ? communityEvents.filter((event) => [event.college, event.country, event.city, event.title, event.description]
      .some((value) => String(value || '').toLocaleLowerCase().includes(query)))
    : communityEvents);
}
collegeFilter.addEventListener('input', applyCollegeFilter);

function updateSignedInState(user) {
  signedInUser = user;
  const signedIn = Boolean(user);
  authStatus.textContent = signedIn
    ? `Signed in as ${user.display_name}. Your event can be shared worldwide.`
    : 'Sign in or create an account to add your college event.';
  authTrigger.hidden = signedIn;
  logoutButton.hidden = !signedIn;
  eventUpload.hidden = !signedIn;
  myRegistrations.hidden = !signedIn;
}
async function loadSession() {
  try {
    const response = await fetch('/api/session', { credentials: 'same-origin' });
    const result = await response.json();
    if (response.ok) {
      updateSignedInState(result.user);
      await loadSubmittedEvents();
    }
  } catch {
    authStatus.textContent = 'Start the app server to sign in and share events.';
  }
}
let authMode = 'login';
function setAuthMode(mode) {
  authMode = mode;
  const signup = mode === 'signup';
  displayNameField.hidden = !signup;
  displayNameField.querySelector('input').required = signup;
  authForm.elements.password.autocomplete = signup ? 'new-password' : 'current-password';
  document.querySelectorAll('.auth-mode').forEach((button) => button.classList.toggle('active', button.dataset.mode === mode));
  document.querySelector('#auth-submit').innerHTML = `${signup ? 'CREATE ACCOUNT' : 'LOG IN'} <span>↗</span>`;
  authMessage.textContent = '';
  authMessage.classList.remove('error');
}
authTrigger.addEventListener('click', () => {
  authForm.hidden = !authForm.hidden;
  if (!authForm.hidden) authForm.elements.email.focus();
});
document.querySelectorAll('.auth-mode').forEach((button) => button.addEventListener('click', () => setAuthMode(button.dataset.mode)));
authForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  authMessage.textContent = 'PLEASE WAIT…';
  authMessage.classList.remove('error');
  const payload = Object.fromEntries(new FormData(authForm).entries());
  try {
    const response = await fetch(`/api/${authMode}`, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Sign-in failed.');
    authForm.reset();
    authForm.hidden = true;
    authMessage.textContent = '';
    updateSignedInState(result.user);
    await loadSubmittedEvents();
  } catch (error) {
    authMessage.textContent = error.message === 'Failed to fetch' ? 'START THE APP SERVER TO SIGN IN.' : error.message;
    authMessage.classList.add('error');
  }
});
logoutButton.addEventListener('click', async () => {
  await fetch('/api/logout', { method: 'POST', credentials: 'same-origin' });
  updateSignedInState(null);
  await loadSubmittedEvents();
});
setAuthMode('login');
loadSession();

const eventDateInput = eventForm.elements.event_date;
const offsetInput = eventForm.elements.event_utc_offset;
function updateEventOffset() {
  const dateValue = eventForm.elements.event_end_date.value || eventDateInput.value || new Date().toISOString().slice(0, 10);
  offsetInput.value = String(-new Date(`${dateValue}T12:00:00`).getTimezoneOffset());
}
eventDateInput.addEventListener('change', updateEventOffset);
updateEventOffset();
eventForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  formMessage.textContent = 'SAVING EVENT…';
  formMessage.classList.remove('error');
  updateEventOffset();
  const payload = Object.fromEntries(new FormData(eventForm).entries());
  try {
    const response = await fetch('/api/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Could not save this event.');
    eventForm.reset();
    formMessage.textContent = 'SAVED! YOUR EVENT IS ON THE BOARD.';
    await loadSubmittedEvents();
  } catch (error) {
    formMessage.textContent = error.message === 'Failed to fetch' ? 'START THE LOCAL SERVER TO SAVE EVENTS.' : error.message;
    formMessage.classList.add('error');
  }
});
loadSubmittedEvents();

function updateCountdown() {
  const remaining = Math.max(0, festDate.getTime() - Date.now());
  const seconds = Math.floor(remaining / 1000);
  document.querySelector('#days').textContent = String(Math.floor(seconds / 86400)).padStart(3, '0');
  document.querySelector('#hours').textContent = String(Math.floor((seconds % 86400) / 3600)).padStart(2, '0');
  document.querySelector('#minutes').textContent = String(Math.floor((seconds % 3600) / 60)).padStart(2, '0');
  document.querySelector('#seconds').textContent = String(seconds % 60).padStart(2, '0');
}
updateCountdown();
setInterval(updateCountdown, 1000);

const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible');
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.12 });
document.querySelectorAll('.reveal').forEach((element) => revealObserver.observe(element));

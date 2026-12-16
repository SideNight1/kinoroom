// Меню, поиск по каталогу и клиентская проверка форм для учебного проекта КАДР.
document.addEventListener('DOMContentLoaded', () => {
  const menuButton = document.querySelector('.menu-toggle');
  const navigation = document.querySelector('.main-nav');
  if (menuButton && navigation) {
    menuButton.addEventListener('click', () => {
      const isOpen = navigation.classList.toggle('open');
      menuButton.setAttribute('aria-expanded', String(isOpen));
      menuButton.setAttribute('aria-label', isOpen ? 'Закрыть меню' : 'Открыть меню');
    });
  }

  document.querySelectorAll('[data-toggle-password]').forEach((button) => {
    button.addEventListener('click', () => {
      const input = document.getElementById(button.dataset.togglePassword);
      if (!input) return;
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      button.textContent = show ? 'Скрыть' : 'Показать';
      button.setAttribute('aria-label', show ? 'Скрыть пароль' : 'Показать пароль');
    });
  });

  const searchInput = document.getElementById('movie-search');
  const cards = [...document.querySelectorAll('#catalog-grid .movie-card')];
  const filterButtons = [...document.querySelectorAll('.filter-chip')];
  if (searchInput && cards.length) {
    let activeGenre = 'all';
    const count = document.getElementById('results-count');
    const empty = document.getElementById('empty-state');
    const updateCatalog = () => {
      const query = searchInput.value.trim().toLocaleLowerCase('ru');
      let visible = 0;
      cards.forEach((card) => {
        const matchesText = card.dataset.title.includes(query) || card.dataset.genre.toLocaleLowerCase('ru').includes(query);
        const matchesGenre = activeGenre === 'all' || card.dataset.genre === activeGenre;
        const show = matchesText && matchesGenre;
        card.hidden = !show;
        if (show) visible += 1;
      });
      if (count) count.innerHTML = `Найдено фильмов <span>·</span> ${visible} ${visible === 1 ? 'история' : visible > 1 && visible < 5 ? 'истории' : 'историй'}`;
      if (empty) empty.hidden = visible !== 0;
    };
    searchInput.addEventListener('input', updateCatalog);
    filterButtons.forEach((button) => {
      button.addEventListener('click', () => {
        activeGenre = button.dataset.filter;
        filterButtons.forEach((item) => {
          const selected = item === button;
          item.classList.toggle('selected', selected);
          item.setAttribute('aria-pressed', String(selected));
        });
        updateCatalog();
      });
    });
  }

  const registrationForm = document.getElementById('register-form');
  if (registrationForm) {
    const fields = {
      fullName: document.getElementById('full-name'),
      email: document.getElementById('email'),
      username: document.getElementById('username'),
      password: document.getElementById('password'),
      confirmation: document.getElementById('password-confirm'),
    };
    const errors = {
      fullName: document.getElementById('full-name-error'),
      email: document.getElementById('email-error'),
      username: document.getElementById('username-error'),
      password: document.getElementById('password-error'),
      confirmation: document.getElementById('password-confirm-error'),
    };
    const message = document.getElementById('register-message');
    const setError = (key, text) => {
      errors[key].textContent = text;
      fields[key].setAttribute('aria-invalid', String(Boolean(text)));
    };
    registrationForm.addEventListener('submit', (event) => {
      event.preventDefault();
      message.textContent = '';
      message.className = 'form-message';
      const values = Object.fromEntries(Object.entries(fields).map(([key, input]) => [key, input.value.trim()]));
      Object.keys(errors).forEach((key) => setError(key, ''));
      if (!values.fullName) setError('fullName', 'Укажи своё имя.');
      if (!values.email) setError('email', 'Укажи электронную почту.');
      else if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(values.email)) setError('email', 'Проверь формат электронной почты.');
      if (!values.username) setError('username', 'Придумай логин.');
      if (!values.password) setError('password', 'Придумай пароль.');
      else if (values.password.length < 8) setError('password', 'Пароль должен содержать не менее 8 символов.');
      if (!values.confirmation) setError('confirmation', 'Повтори пароль.');
      else if (values.password !== values.confirmation) setError('confirmation', 'Пароли не совпадают.');
      const firstInvalid = Object.values(fields).find((input) => input.getAttribute('aria-invalid') === 'true');
      if (firstInvalid) {
        firstInvalid.focus();
        return;
      }
      message.textContent = 'Отлично! Все поля заполнены корректно. В учебной версии данные никуда не отправляются.';
      message.classList.add('success');
    });
    Object.entries(fields).forEach(([key, input]) => {
      input.addEventListener('input', () => {
        if (input.getAttribute('aria-invalid') === 'true') setError(key, '');
        if (key === 'password' && fields.confirmation.value && fields.confirmation.value !== input.value) setError('confirmation', 'Пароли не совпадают.');
        else if (key === 'password' && fields.confirmation.value === input.value) setError('confirmation', '');
      });
    });
  }

  document.querySelectorAll('form[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  const loginForm = document.getElementById('login-form');
  if (loginForm) {
    const email = document.getElementById('login-email');
    const password = document.getElementById('login-password');
    const emailError = document.getElementById('login-email-error');
    const passwordError = document.getElementById('login-password-error');
    const message = document.getElementById('login-message');
    loginForm.addEventListener('submit', (event) => {
      event.preventDefault();
      emailError.textContent = '';
      passwordError.textContent = '';
      message.textContent = '';
      email.setAttribute('aria-invalid', 'false');
      password.setAttribute('aria-invalid', 'false');
      if (!email.value.trim()) { emailError.textContent = 'Укажи электронную почту.'; email.setAttribute('aria-invalid', 'true'); }
      else if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email.value.trim())) { emailError.textContent = 'Проверь формат электронной почты.'; email.setAttribute('aria-invalid', 'true'); }
      if (!password.value) { passwordError.textContent = 'Введи пароль.'; password.setAttribute('aria-invalid', 'true'); }
      const firstInvalid = loginForm.querySelector('[aria-invalid="true"]');
      if (firstInvalid) { firstInvalid.focus(); return; }
      message.textContent = 'Поля заполнены. Серверная авторизация в этой учебной работе не реализована.';
    });
  }
});

const query = new URLSearchParams(location.search);
const labels = {
  vi: { navigation: 'Điều hướng chính', overview: 'Tổng quan', ask: 'Hỏi AI', about: 'Giới thiệu', language: 'Ngôn ngữ', theme: 'Đổi giao diện sáng / tối', demo: 'Dữ liệu mô phỏng' },
  en: { navigation: 'Main navigation', overview: 'Overview', ask: 'Ask AI', about: 'About', language: 'Language', theme: 'Toggle light / dark mode', demo: 'Simulated data' },
};
const icons = {
  light: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>',
  dark: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>',
};

export function startPreferences(onLanguageChange) {
  const root = document.documentElement;
  const themeButton = document.getElementById('theme');
  const languageButtons = document.querySelectorAll('[data-lang]');
  const setLanguage = (language) => {
    root.lang = language;
    localStorage.setItem('classynex-lang', language);
    const text = labels[language];
    document.querySelectorAll('[data-shell]').forEach((element) => {
      element.textContent = text[element.dataset.shell];
    });
    document.querySelectorAll('[data-shell-label]').forEach((element) => {
      element.setAttribute('aria-label', text[element.dataset.shellLabel]);
    });
    languageButtons.forEach((button) => {
      button.setAttribute('aria-pressed', String(button.dataset.lang === language));
    });
    onLanguageChange(language);
  };
  const setTheme = (theme) => {
    root.dataset.theme = theme;
    localStorage.setItem('classynex-theme', theme);
    themeButton.innerHTML = icons[theme];
    themeButton.setAttribute('aria-pressed', String(theme === 'dark'));
  };
  const savedTheme = query.get('theme') || localStorage.getItem('classynex-theme');
  const preferredTheme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  setTheme(Object.hasOwn(icons, savedTheme) ? savedTheme : preferredTheme);
  const savedLanguage = query.get('lang') || localStorage.getItem('classynex-lang');
  setLanguage(savedLanguage === 'en' ? 'en' : 'vi');

  languageButtons.forEach((button) => {
    button.addEventListener('click', () => setLanguage(button.dataset.lang));
  });
  themeButton.addEventListener('click', () => setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark'));
}

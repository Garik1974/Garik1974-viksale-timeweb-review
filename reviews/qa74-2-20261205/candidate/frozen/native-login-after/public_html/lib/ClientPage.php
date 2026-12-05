<?php
declare(strict_types=1);
if (!defined('VIKSALE_CLIENT_ENTRY')) { http_response_code(404); exit; }

function clientPageStart(
    string $title,
    bool $overviewTheme = false,
    bool $registrationWelcome = false,
    bool $loginTheme = false
): void
{
    header('Content-Type: text/html; charset=UTF-8');
    echo '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">';
    echo '<meta name="csrf-token" content="' . esc(csrfToken()) . '"><title>' . esc($title) . ' — ВикСейл</title>';
    if ($registrationWelcome) {
        echo '<link rel="stylesheet" href="/account/assets/welcome/registration-welcome.css">';
        echo '<script src="/account/assets/welcome/registration-welcome.js" defer></script>';
    }
    if ($overviewTheme) {
        echo '<link rel="stylesheet" href="/account/assets/client-shell.css"><link rel="stylesheet" href="/account/assets/vs-lk-core.min.css"><link rel="stylesheet" href="/assets/client-overview-theme.css?v=ed226c00fe67"><link rel="stylesheet" href="/assets/account-cabinet.css"><script src="/assets/account-cabinet.js" defer></script>';
        echo <<<'HTML'
<style>
@media (max-width: 900px) {
  .client-overview-page .lk-aside.is-collapsible .lk-menu-btn {
    min-height: 44px;
    padding: 8px 14px;
    border: 1px solid var(--co-line);
    border-radius: 12px;
    background: var(--co-surface);
    color: var(--co-text);
    font: inherit;
    cursor: pointer;
  }
  .client-overview-page .lk-aside.is-collapsible .lk-menu-btn:focus-visible {
    outline: 2px solid var(--co-focus);
  }
}
@media (max-width: 600px) {
  .client-overview-page .lk-header__in {
    flex-wrap: nowrap;
    gap: 8px;
    padding: 8px 16px;
  }
  .client-overview-page .lk-header__brand img { width: 101px; }
  .client-overview-page .lk-header__actions {
    flex-wrap: nowrap;
    justify-content: flex-end;
    gap: 6px;
  }
  .client-overview-page .lk-header__actions .vsl-btn { min-height: 44px; }
  .client-overview-page .lk-header__actions > a.vsl-btn--main,
  .client-overview-page .lk-header__actions > button[data-client-overview-theme] {
    width: 44px;
    min-width: 44px;
    padding: 0;
    font-size: 0;
    gap: 0;
  }
  .client-overview-page .lk-header__actions > a.vsl-btn--main::before {
    content: "+" / "";
    font-size: 22px;
  }
  .client-overview-page .lk-header__actions > button[data-client-overview-theme]::before {
    content: "☀" / "";
    font-size: 18px;
  }
  .client-overview-page.light-theme .lk-header__actions > button[data-client-overview-theme]::before {
    content: "☾" / "";
  }
  .client-overview-page .lk-header__actions form .vsl-btn { padding-inline: 10px; }
}
</style>
</head><body class="client-overview-page">
HTML;
        echo '<script src="/assets/client-overview-theme.js?v=812c2eb2193c"></script>';
        require dirname(__DIR__) . '/templates/account-header.php';
    } elseif ($loginTheme) {
        echo <<<'HTML'
<link rel="stylesheet" href="/account/assets/client-shell.css">
<style>
body.client-login-page {
  --login-background: #15152a;
  --login-surface: #22223d;
  --login-control: #2b2b4b;
  --login-text: #e9e9f5;
  --login-border: rgba(233, 233, 245, .12);
  --login-focus: #a99fff;
  background: var(--login-background);
  color: var(--login-text);
  color-scheme: dark;
}
body.client-login-page.light-theme {
  --login-background: var(--vs-l-bg, #fff);
  --login-surface: var(--vs-l-s1, #ece3d8);
  --login-control: var(--vs-l-s2, #dfd3c4);
  --login-text: #1b1c33;
  --login-border: rgba(27, 28, 51, .12);
  --login-focus: #5047c9;
  color-scheme: light;
}
.client-login-header {
  background: var(--login-surface);
  border-bottom: 1px solid var(--login-border);
}
.client-login-header__in {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  max-width: 1100px;
  min-height: 60px;
  margin: 0 auto;
  padding: 8px 16px;
}
.client-login-header__brand { display: inline-flex; align-items: center; min-height: 44px; }
.client-login-header__brand img { display: block; width: auto; height: 32px; }
.client-login-header__brand .client-login-header__logo-light,
.client-login-page.light-theme .client-login-header__logo-dark { display: none; }
.client-login-page.light-theme .client-login-header__logo-light { display: block; }
.client-login-header__theme {
  min-height: 44px;
  padding: 6px 12px;
  border: 1px solid var(--login-border);
  border-radius: 12px;
  background: var(--login-control);
  color: var(--login-text);
  font: inherit;
  font-size: 14px;
  cursor: pointer;
}
.client-login-header :focus-visible { outline: 2px solid var(--login-focus); }
</style>
</head>
<body class="client-overview-page client-login-page">
<script src="/assets/client-overview-theme.js?v=812c2eb2193c"></script>
<header class="client-login-header">
  <div class="client-login-header__in">
    <a class="client-login-header__brand" href="/" aria-label="ВикСейл — на главную">
      <img class="client-login-header__logo-dark" src="/assets/home/img/logo-text.webp" width="108" height="32" alt="ВикСейл">
      <img class="client-login-header__logo-light" src="/assets/home/img/logo-text-light.webp" width="108" height="32" alt="ВикСейл">
    </a>
    <button class="client-login-header__theme" type="button" data-client-overview-theme hidden>Светлая тема</button>
  </div>
</header>
HTML;
    } else {
        echo '<link rel="stylesheet" href="/account/assets/client-shell.css"></head><body>';
        echo '<header class="client-header"><a href="/">ВикСейл</a><span>Кабинет клиента</span></header>';
    }
}
function clientPageFinish(): never
{
    if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
    echo '</body></html>'; exit;
}

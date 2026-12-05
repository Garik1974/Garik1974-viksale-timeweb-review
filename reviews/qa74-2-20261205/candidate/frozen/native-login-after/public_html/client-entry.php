<?php
declare(strict_types=1);
if (!defined('VIKSALE_CLIENT_ENTRY') || !defined('VIKSALE_CLIENT_ROUTE')) { http_response_code(404); exit; }
require __DIR__ . '/customer-bootstrap.php';

require_once __DIR__ . '/lib/ClientPage.php';

function clientFormToken(string $field, string $namespace): void
{
    if (stripos((string)($_SERVER['CONTENT_TYPE'] ?? ''), 'application/x-www-form-urlencoded') !== 0
        || (int)($_SERVER['CONTENT_LENGTH'] ?? 0) > 4096) vslErr(400, 'BAD_FORM');
    $value = $_POST[$field] ?? null; $expected = $_SESSION['csrf'][$namespace] ?? null;
    if (!is_string($value) || !is_string($expected) || strlen($value) !== 64 || !hash_equals($expected, $value)) vslErr(403, 'CSRF');
}

/** Own bound references only; status and receipt remain the protected reader's authority. */
function clientOverviewBoundRefs(PDO $pdo, int $uid): array
{
    if ($uid < 1 || $uid > 2147483647) throw new RuntimeException('OVERVIEW_REFS_UNAVAILABLE');
    $statement = $pdo->prepare("SELECT id AS draft_id, listing_id AS ad_id FROM vs_addad_drafts WHERE user_id = ? AND kind = 'draft' AND listing_id IS NOT NULL AND listing_id > 0 ORDER BY id DESC LIMIT 5");
    $statement->execute([$uid]);
    $rows = $statement->fetchAll(PDO::FETCH_ASSOC);
    if (count($rows) > 5) throw new RuntimeException('OVERVIEW_REFS_UNAVAILABLE');
    $id = static function (mixed $value): int {
        if (is_int($value) && $value > 0 && $value <= 2147483647) return $value;
        if (is_string($value) && preg_match('/\A[1-9][0-9]{0,9}\z/D', $value)
            && (int)$value <= 2147483647) return (int)$value;
        throw new RuntimeException('OVERVIEW_REFS_UNAVAILABLE');
    };
    $refs = []; $seen = [];
    foreach ($rows as $row) {
        if (!is_array($row) || array_keys($row) !== ['draft_id','ad_id']) throw new RuntimeException('OVERVIEW_REFS_UNAVAILABLE');
        $draftId = $id($row['draft_id']); $adId = $id($row['ad_id']);
        if (isset($seen[$adId])) continue;
        $seen[$adId] = true; $refs[] = ['draftId'=>$draftId,'adId'=>$adId];
    }
    return $refs;
}



$route = VIKSALE_CLIENT_ROUTE;
if (in_array($route, ['security-end', 'security-end-others', 'security-its-me', 'security-not-me'], true)) {
    require __DIR__ . '/client-security-device-entry.php';
    exit;
}
if (in_array($route, ['send','check','register'], true)) {
    if (currentUserId() > 0) vslErr(409, 'ALREADY_LOGGED', 'Вы уже вошли в аккаунт');
    $input = vslInput();
    if ($route === 'register') {
        require __DIR__ . '/lib/ClientRegistrationWelcome.php';
        vslOk(clientQueueRegistrationWelcome(ClientRegistrationAdapter::register($input)));
    }
    if ($route === 'check' && array_key_exists('resume', $input)) {
        $resume = $input['resume'];
        if (count($input) !== 1 || !is_string($resume) || !preg_match('/\A[a-f0-9]{32}\z/D', $resume)) vslErr(400, 'BAD_INPUT');
        $pending = $_SESSION['vse_login'] ?? null;
        if (!is_array($pending) || ($pending['ch'] ?? null) !== 'email' || !is_string($pending['to'] ?? null)
            || !is_string($pending['resume'] ?? null) || !hash_equals($pending['resume'], $resume)) vslOk(['state' => null]);
        vsrRateSess('enter_resume', 30, 3600);
        $email = $pending['to'];
        $registration = ClientRegistrationAdapter::resume($email);
        if ($registration !== null) vslOk(['state' => 'registration', 'login' => $email, 'registration' => $registration]);
        $now = time();
        $code = (int)($pending['at'] ?? 0) >= $now - VSR_CODE_TTL
            && (int)($_SESSION['vse_privacy_at'] ?? 0) >= $now - VSR_CODE_TTL
            && ClientRegistrationAdapter::canResumeCode($email) ? vseMailCodeResume($email) : null;
        vslOk($code === null ? ['state' => null] : ['state' => 'code', 'login' => $email] + $code);
    }
    $email = clientEmailTarget($input['login'] ?? null);
    if ($route === 'send') {
        if (($input['privacy'] ?? null) !== true) vslErr(422, 'CONSENT_REQUIRED', 'Отметьте согласие на обработку персональных данных');
        vslRateIp('enter_send', 20, 3600); vsrRateSess('enter_send', 10, 3600);
        $context = ClientRegistrationAdapter::privacyContext($input);
        $resume = bin2hex(random_bytes(16));
        usleep(random_int(40000, 120000));
        $result = clientWithLock('send-ip|' . vsFullBoardRemoteAddress(), static fn(): array =>
            clientWithLock('send-target|' . $email, static fn(): array => vseMailCodeSend($email)));
        $_SESSION['vse_privacy_at'] = time();
        $_SESSION['vse_login'] = ['ch' => 'email', 'to' => $email, 'at' => time(), 'resume' => $resume];
        ClientRegistrationAdapter::privacySent($email, $context);
        vslOk($result + ['channel' => 'email', 'call' => false, 'resume' => $resume]);
    }
    vslRateIp('enter_check', 30, 3600); vsrRateSess('enter_check', 30, 3600);
    $pending = $_SESSION['vse_login'] ?? null;
    if (!is_array($pending) || ($pending['ch'] ?? '') !== 'email' || ($pending['to'] ?? '') !== $email
        || (int)($_SESSION['vse_privacy_at'] ?? 0) < time() - VSR_CODE_TTL
        || (int)($pending['at'] ?? 0) < time() - VSR_CODE_TTL) vslErr(409, 'NO_CODE', 'Сначала нажмите «Получить код»');
    if (isset($input['via'])) vslErr(503, 'CHANNEL_OFF', 'Доступен код из письма');
    vseMailCodeCheck($email, $input['code'] ?? '',
        static fn() => \VikSale\Board\CustomerSecurity\ClientSecurityLocal::emailMismatch($email));
    vslOk(clientAfterProof($email));
}
if ($route === 'messages') {
    $target = ClientMessageAddress::parse((string)($_SERVER['QUERY_STRING'] ?? ''));
    if ($target === null) {
        http_response_code(400);
        header('Content-Type: text/plain; charset=UTF-8');
        if ($_SERVER['REQUEST_METHOD'] !== 'HEAD') echo 'Некорректный адрес диалога';
        exit;
    }
    $customer = clientCurrent(true);
    if (!$customer) {
        $login = '/account/login';
        if ($_SERVER['REQUEST_METHOD'] === 'GET') {
            $nonce = bin2hex(random_bytes(16));
            $_SESSION['client_post_login_message'] = ['target' => $target, 'nonce' => $nonce, 'expires' => time() + VSR_CODE_TTL];
            $login .= '?message=' . $nonce;
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: ' . $login, true, 303);
        exit;
    }
    if (!clientMessagesAvailable(db())) {
        http_response_code(503);
        header('Content-Type: text/plain; charset=UTF-8');
        if ($_SERVER['REQUEST_METHOD'] !== 'HEAD') echo 'Сообщения временно недоступны';
        exit;
    }
    if ($_SERVER['REQUEST_METHOD'] === 'HEAD') exit;
    $messageAdId = $target['ad'] ?? null;
    $messageChatId = $target['chat'] ?? null;
    $lkActive = 'messages';
    clientPageStart('Сообщения', true);
    echo '<div class="lk">';
    require __DIR__ . '/templates/account-navigation.php';
    echo '<main class="lk-main">';
    require __DIR__ . '/templates/account-messages.php';
    echo '</main></div>';
    clientPageFinish();
}
if ($route === 'overview-api') {
    $customer = clientCurrent(true);
    if (!$customer) vslErr(401, 'AUTH', 'Войдите в клиентский профиль');
    try { $boundRefs = clientOverviewBoundRefs(db(), (int)$customer['id']); }
    catch (Throwable) { vslErr(503, 'OVERVIEW_UNAVAILABLE', 'Кабинет сейчас недоступен'); }
    $statement = db()->prepare("SELECT COUNT(*) AS total, COUNT(CASE WHEN status='rejected' THEN 1 END) AS needs_fix
        FROM ads WHERE user_account_id = ?");
    $statement->execute([(int)$customer['id']]);
    $ads = $statement->fetch(PDO::FETCH_ASSOC);
    $needsFix = (int)$ads['needs_fix'];
    vslOk(['user' => ['first_name' => (string)($customer['display_name'] ?? '')],
        'tiles' => ['ads_total' => (int)$ads['total']],
        'own_bound_refs' => $boundRefs,
        'flags' => ['newcomer_checklist' => false, 'recent_notifications' => false],
        'attention' => $needsFix > 0 ? [['kind' => 'fix', 'n' => $needsFix]] : [],
        'nav' => ['ads_fix' => $needsFix],
        'availability' => ['messages' => clientMessagesAvailable(db()), 'wallet' => false, 'coins' => false, 'create_ad' => true]]);
}
if ($route === 'registration-legal') {
    $slug=basename(explode('?',(string)($_SERVER['REQUEST_URI']??''),2)[0]);
    $version=$_GET['v']??'';
    if (!is_string($version)) vslErr(400,'BAD_INPUT');
    $document=ClientRegistrationAdapter::document($slug,$version);
    header('Content-Type: text/html; charset=UTF-8');
    echo '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'.esc((string)$document['title']).'</title><main><h1>'.esc((string)$document['title']).'</h1><p>Опубликованная редакция: '.esc((string)$document['version']).'</p><pre style="white-space:pre-wrap">'.esc((string)$document['body']).'</pre></main></html>';
    clientPageFinish();
}
if ($route === 'logout') {
    clientFormToken('csrf', 'client_auth');
    $uid = currentUserId();
    if ($uid > 0) {
        vslAudit($uid, 'logout');
        \VikSale\Board\CustomerSecurity\ClientSecurityLocal::logout($uid);
    }
    $_SESSION = [];
    if (!session_regenerate_id(true)) throw new RuntimeException('SESSION_ROTATION_FAILED');
    if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
    header('Location: /account/login', true, 303); exit;
}
if ($route === 'login') {
    if ($_SERVER['REQUEST_METHOD'] === 'GET') {
        $intent = $_SESSION['client_post_login_message'] ?? null;
        $query = (string)($_SERVER['QUERY_STRING'] ?? '');
        if (clientMessageIntentFresh($intent)
            && preg_match('/\Amessage=([a-f0-9]{32})\z/D', $query, $match)
            && hash_equals($intent['nonce'], $match[1])) {
            $_SESSION['client_post_login_return'] = '/account/messages/';
            $_SESSION['client_post_login_message']['confirmed'] = true;
        } else {
            unset($_SESSION['client_post_login_message']);
            if (($_SESSION['client_post_login_return'] ?? null) === '/account/messages/') {
                unset($_SESSION['client_post_login_return']);
            }
        }
    }
    if (currentUserId() > 0) {
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/', true, 303); exit;
    }
    $clientRegContext=ClientRegistrationAdapter::pageContext();
    clientPageStart($clientRegContext ? 'Вход / регистрация' : 'Вход', loginTheme: true);
    require __DIR__ . '/templates/login-page.php';
    clientPageFinish();
}
if (in_array($route, ['own-ads-withdraw', 'own-ads-reactivate'], true)) {
    require dirname(__DIR__) . '/private/owner-ad-withdrawal/OwnerAdWithdrawalRuntime.php';
    require dirname(__DIR__) . '/private/owner-ad-withdrawal/OwnerAdReactivationRuntime.php';
    require dirname(__DIR__) . '/private/placement-quota/PlacementRuntime.php';
    require dirname(__DIR__) . '/private/owner-ad-withdrawal/handler.php';
    $origin = vsFullBoardOrigin();
    $reactivation = null;
    $ownerLaunchPolicy = null;
    try {
        $reactivation = \VikSale\Board\OwnerAds\OwnerAdReactivationRuntime::local();
        if ($reactivation !== null) $ownerLaunchPolicy = \VikSale\Board\Placement\PlacementRuntime::publicationPolicy();
    } catch (RuntimeException | JsonException) {
        $reactivation = null;
        error_log('OWNER_AD_REACTIVATION_CONFIG_UNAVAILABLE');
    }
    if ($route === 'own-ads-reactivate') {
        if ($reactivation === null || $ownerLaunchPolicy === null) vslErr(404, 'OWNER_AD_REACTIVATION_DISABLED');
        \VikSale\Board\OwnerAds\handleOwnerAdReactivation($reactivation->connect(...), $origin, $ownerLaunchPolicy);
    }

    $withdrawal = \VikSale\Board\OwnerAds\OwnerAdWithdrawalRuntime::local();
    if ($withdrawal === null) vslErr(404, 'OWNER_AD_WITHDRAWAL_DISABLED');
    if ($reactivation !== null) \VikSale\Board\OwnerAds\handleOwnerAdWithdrawal($reactivation->connect(...), $origin, true);
    \VikSale\Board\OwnerAds\handleOwnerAdWithdrawal($withdrawal->connect(...), $origin);
}
if ($route === 'own-ads') {
    $customer = clientCurrent(true);
    if (!$customer) {
        $_SESSION['client_post_login_return'] = '/account/ads/';
        unset($_SESSION['client_post_login_category']);
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/login', true, 303); exit;
    }
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'HEAD') {
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        exit;
    }
    $ownerWithdrawalEnabled = false;
    $ownerWithdrawal = null;
    $ownerReactivation = null;
    $ownerLaunchPolicy = null;
    try {
        require dirname(__DIR__) . '/private/owner-ad-withdrawal/OwnerAdWithdrawalRuntime.php';
        $ownerWithdrawal = \VikSale\Board\OwnerAds\OwnerAdWithdrawalRuntime::local();
        $ownerWithdrawalEnabled = $ownerWithdrawal !== null;
    } catch (RuntimeException | JsonException) {
        error_log('OWNER_AD_WITHDRAWAL_CONFIG_UNAVAILABLE');
    }
    if (($_GET['status'] ?? '') === 'archive' || ($_GET['status'] ?? '') === 'done') {
        try {
            require dirname(__DIR__) . '/private/owner-ad-withdrawal/OwnerAdReactivationRuntime.php';
            $ownerReactivation = \VikSale\Board\OwnerAds\OwnerAdReactivationRuntime::local();
            if ($ownerReactivation !== null) {
                require dirname(__DIR__) . '/private/placement-quota/PlacementRuntime.php';
                $ownerLaunchPolicy = \VikSale\Board\Placement\PlacementRuntime::publicationPolicy();
            }
        } catch (RuntimeException | JsonException) {
            error_log('OWNER_AD_REACTIVATION_CONFIG_UNAVAILABLE');
        }
    }
    require __DIR__ . '/templates/account-ads.php';
    clientPageFinish();
}
if ($route === 'favorites-session') {
    if ($_GET !== [] || in_array(strtolower((string)($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '')), ['same-site','cross-site'], true)) vslErr(403, 'ORIGIN');
    $customer = clientCurrent(true);
    if ($customer===null) clientJson(['authenticated'=>false]);
    require_once dirname(__DIR__) . '/private/favorites/ViewedListings.php';
    clientJson(['authenticated'=>true,'csrf'=>csrfToken(),'viewed'=>\VikSale\Board\Favorites\ViewedListings::available(db())]);
}
if ($route === 'favorites') {
    $customer = clientCurrent(true);
    $method = $_SERVER['REQUEST_METHOD'] ?? '';
    if (!$customer) {
        if ($method === 'GET') {
            $_SESSION['client_post_login_return'] = '/account/favorites/';
            unset($_SESSION['client_post_login_category']);
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/login', true, 303); exit;
    }
    if ($method === 'HEAD') {
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        exit;
    }
    require dirname(__DIR__) . '/private/favorites/Favorites.php';
    $sort = $_GET['sort'] ?? 'def';
    $cat = $_GET['cat'] ?? 'all';
    $page = $_GET['page'] ?? '1';
    if (!in_array($sort, ['def','cheap','dear','added'], true) || !is_string($page) || !is_string($cat)
        || !preg_match('/\A[1-9][0-9]{0,2}\z/', $page) || (int)$page > 100
        || ($cat !== 'all' && (!preg_match('/\A[1-9][0-9]{0,9}\z/', $cat) || (int)$cat > 2147483647))) vslErr(400, 'BAD_INPUT');
    $page = (int)$page;
    $favoriteStore = new \VikSale\Board\Favorites\Favorites(db(), (int)$customer['id']);
    $tab = $_GET['tab'] ?? 'ads';
    $folder = $_GET['folder'] ?? 'all';
    $compareEnabled = $favoriteStore->comparisonEnabled();
    $tabs = $compareEnabled ? ['ads', 'folders', 'compare'] : ['ads', 'folders'];
    require_once dirname(__DIR__) . '/private/favorites/ViewedListings.php';
    $viewed = new \VikSale\Board\Favorites\ViewedListings(db(),(int)$customer['id']);
    $viewedEnabled = $viewed::available(db());
    if ($viewedEnabled) $tabs[] = 'viewed';
    require_once __DIR__ . '/lib/ClientSavedSearches.php';
    $savedSearchesEnabled = clientSavedSearchesAvailable(db());
    if ($savedSearchesEnabled) $tabs[] = 'searches';
    if ($tab === 'searches' && !$savedSearchesEnabled) {
        vslErr(503, 'SAVED_SEARCH_UNAVAILABLE', 'Сохранённые поиски временно недоступны.');
    }
    if (!in_array($tab, $tabs, true) || !is_string($folder)) vslErr(400, 'BAD_INPUT');
    if ($folder !== 'all' && $folder !== 'none') {
        if (!preg_match('/\A[1-9][0-9]{0,9}\z/', $folder) || (int)$folder > 2147483647) vslErr(400, 'BAD_INPUT');
        $folder = (int)$folder;
    }
    $favorites = $favoriteStore->list($page, $sort, $cat === 'all' ? null : (int)$cat, $folder);
    if ($favorites === null) vslErr(404, 'NOT_FOUND', 'Подборка недоступна');
    $favoriteFolders = $favoriteStore->folders();
    $favoriteComparison = $compareEnabled ? $favoriteStore->comparison() : null;
    $viewedCount = $viewedEnabled ? $viewed->count() : 0;
    $viewedPage = $tab==='viewed' ? min(10,$page) : 1;
    $viewedData = $tab==='viewed' ? $viewed->list($viewedPage) : null;
    $savedSearchData = $tab === 'searches' ? clientSavedSearches((int)$customer['id'])->listings() : null;
    $lkActive = 'favorites';
    $lkCounts = ['favorites' => $favorites['counts']['ads']];
    clientPageStart('Избранное', true);
    echo '<div class="lk">';
    require __DIR__ . '/templates/account-navigation.php';
    echo '<main class="lk-main">';
    require __DIR__ . '/templates/account-favorites.php';
    echo '</main></div>';
    clientPageFinish();
}
if ($route === 'orders') {
    $customer = clientCurrent(true);
    if (!$customer) {
        if (($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') {
            $_SESSION['client_post_login_return'] = '/account/orders/';
            unset($_SESSION['client_post_login_category']);
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/login', true, 303); exit;
    }
    require_once dirname(__DIR__) . '/private/board-messages/BoardAgreements.php';
    if (!BoardAgreements::available(db())) vslErr(503,'ORDERS_UNAVAILABLE');
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'HEAD') exit;
    $lkActive = 'orders';
    clientPageStart('Заказы и сделки', true);
    echo '<div class="lk">';
    require __DIR__ . '/templates/account-navigation.php';
    echo '<main class="lk-main">';
    require __DIR__ . '/templates/account-orders.php';
    echo '</main></div>';
    clientPageFinish();
}
if ($route === 'notifications') {
    require __DIR__ . '/lib/ClientNotifications.php';
    $method = $_SERVER['REQUEST_METHOD'] ?? '';
    $customer = clientCurrent(true);
    if (!$customer) {
        if ($method === 'POST') vslErr(401, 'AUTH');
        if ($method === 'GET') {
            $_SESSION['client_post_login_return'] = '/account/notifications/';
            $_SESSION['client_post_login_notifications'] = clientNotificationSelection($_GET);
            unset($_SESSION['client_post_login_category']);
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/login', true, 303); exit;
    }
    if ($method === 'HEAD') {
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        exit;
    }
    $selection = clientNotificationSelection($_GET);
    if ($selection === null) vslErr(400, 'BAD_INPUT');
    $category = $selection['cat'];
    $unreadValue = $selection['unread'];
    $page = (int)$selection['page'];
    $uid = (int)$customer['id'];
    if ($method === 'POST') {
        clientFormToken('csrf', 'client_auth');
        $opening = array_key_exists('open', $_POST);
        $action = $opening ? $_POST['open'] : ($_POST['mark'] ?? null);
        if ($opening && array_diff(array_keys($_POST), ['csrf', 'open'])) vslErr(400, 'BAD_INPUT');
        if (($opening || $action !== 'all') && !clientNotificationId($action)) vslErr(400, 'BAD_INPUT');
        vslRateIp('notification_read_write', 60, 600);
        if ($opening) {
            $destination = clientNotificationOpen(db(), $uid, $category, $action);
            if ($destination === null) vslErr(404, 'NOT_FOUND');
        } else {
            clientNotificationMark(db(), $uid, $category, $action === 'all' ? null : $action);
            $destination = '/account/notifications/?' . http_build_query(
                ['cat' => $category, 'unread' => $unreadValue, 'page' => $page], '', '&', PHP_QUERY_RFC3986);
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: ' . $destination, true, 303);
        exit;
    }
    $unread = $unreadValue === '1';
    $items = clientNotificationRows(db(), $uid, $category, $unread, $page);
    $more = count($items) > 30;
    if ($more) array_pop($items);
    $noticeCounts = clientNotificationUnread(db(), $uid);
    $lkCounts = ['notifications' => $noticeCounts['all']];
    $lkActive = 'notifications';
    clientPageStart('Уведомления', true);
    echo '<div class="lk">';
    require __DIR__ . '/templates/account-navigation.php';
    echo '<main class="lk-main">';
    require __DIR__ . '/templates/account-notifications.php';
    echo '</main></div>';
    clientPageFinish();
}
if (in_array($route, ['overview', 'profile', 'security', 'viksale-id', 'business'], true)) {
    if ($route !== 'overview') header('Cache-Control: no-store, private');
    $customer = clientCurrent($route !== 'overview');
    if (!$customer) {
        if ($route !== 'overview' && ($_SERVER['REQUEST_METHOD'] ?? '') === 'GET') {
            $_SESSION['client_post_login_return'] = $route === 'business' ? '/account/business' : '/account/' . $route . '/';
            unset($_SESSION['client_post_login_category']);
        }
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        header('Location: /account/login', true, 303); exit;
    }
    if (in_array($route, ['profile', 'business'], true)) {
        require_once __DIR__ . '/lib/ClientBusinessVerification.php';
        $businessVerification = clientOwnBusinessVerification(db(), (int)$customer['id']);
        if ($route === 'business' && $businessVerification === null) vslErr(503, 'BUSINESS_STATUS_UNAVAILABLE');
    }
    if (($_SERVER['REQUEST_METHOD'] ?? '') === 'HEAD') {
        if (!session_write_close()) throw new RuntimeException('SESSION_SAVE_FAILED');
        exit;
    }
    if ($route === 'security') {
        $securityHistory = null;
        $securityDevices = null;
        $securityDeviceControls = \VikSale\Board\CustomerSecurity\ClientSecurityLocal::deviceControlsEnabled();
        $securityLoginReview = \VikSale\Board\CustomerSecurity\ClientSecurityLocal::loginReviewEnabled();
        $securityDeviceIp = null;
        $securityHistoryFilter = match ($_GET['history'] ?? null) {
            'ok' => 'ok',
            'fail' => 'fail',
            default => 'all',
        };
        $securityHistoryExpanded = ($_GET['more'] ?? null) === '1';
        $sessionToken = $_SESSION['vss_token'] ?? null;
        if (is_string($sessionToken)) {
            try {
                require_once dirname(__DIR__) . '/private/customer-security/ClientSecurityHistory.php';
                $securityHistory = \VikSale\Board\CustomerSecurity\ClientSecurityHistory::read(
                    db(), (int)$customer['id'], $sessionToken, $securityLoginReview
                );
            } catch (Throwable) {
                error_log('CLIENT_SECURITY_HISTORY_UNAVAILABLE');
            }
            try {
                $securityDevices = \VikSale\Board\CustomerSecurity\ClientSecurityHistory::devices(
                    db(), (int)$customer['id'], $sessionToken
                );
                $address = $_SERVER['REMOTE_ADDR'] ?? null;
                if ($securityDevices !== null && is_string($address)) {
                    $securityDeviceIp = \VikSale\Board\CustomerSecurity\ClientSecurityHistory::maskCurrentAddress($address);
                }
            } catch (Throwable) {
                error_log('CLIENT_SECURITY_DEVICES_UNAVAILABLE');
            }
        }
    }
    $profileMembership = null;
    if ($route === 'profile') {
        try {
            $statement = db()->prepare('CALL vs_client_own_profile_membership(?,?,?)');
            $statement->execute([(int)$customer['id'], $customer['email'], $customer['email_verified_at']]);
            try {
                $value = $statement->fetchColumn();
                $profileMembership = is_string($value) ? $value : null;
            } finally {
                $statement->closeCursor();
            }
        } catch (PDOException $error) {
            if (!in_array((int)($error->errorInfo[1] ?? 0), [1305,1370], true)) error_log('CLIENT_PROFILE_MEMBERSHIP_UNAVAILABLE');
        }
    }
    $lkActive = $route === 'business' ? 'profile' : $route;
    $registrationHelper = null;
    if ($route === 'overview') {
        require __DIR__ . '/lib/ClientRegistrationWelcome.php';
        $registrationHelper = clientTakeRegistrationWelcome((int)$customer['id']);
    }
    if (in_array($route, ['profile', 'viksale-id'], true)) {
        require_once __DIR__ . '/lib/ClientViksaleId.php';
        $ownerViksaleId = clientOwnViksaleId($customer);
    }
    $title = match ($route) {
        'profile' => 'Управление профилем',
        'security' => 'Безопасность',
        'viksale-id' => 'ВикСейл ID',
        'business' => 'Проверка компании',
        'overview' => 'Обзор',
    };
    clientPageStart($title, true, $registrationHelper !== null);
    echo '<div class="lk">';
    require __DIR__ . '/templates/account-navigation.php';
    echo '<main class="lk-main">';
    if ($registrationHelper !== null) require __DIR__ . '/templates/registration-welcome.php';
    require __DIR__ . '/templates/account-' . $route . '.php';
    echo '</main></div>'; clientPageFinish();
}
throw new LogicException('UNKNOWN_CLIENT_ROUTE');

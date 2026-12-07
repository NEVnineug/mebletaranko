<?php
/**
 * Lead form handler for mebletaranko.ua (works on any PHP hosting).
 * Sends every request from the site forms to the company e-mail and,
 * optionally, to a Telegram chat. Responds with JSON for AJAX requests and
 * redirects to the thank-you page for plain form posts.
 *
 * Configure below (or via environment variables of the hosting).
 */
$CONFIG = [
    'to'        => getenv('LEAD_EMAIL') ?: 'mebletaranko.ua@gmail.com',
    'from'      => getenv('LEAD_FROM') ?: 'no-reply@mebletaranko.ua',
    // Optional Telegram notifications: create a bot with @BotFather, put its token and the chat id here.
    'tg_token'  => getenv('TG_BOT_TOKEN') ?: '',
    'tg_chat'   => getenv('TG_CHAT_ID') ?: '',
    'thanks'    => '/ua/dyakuyemo/',
];

header('X-Content-Type-Options: nosniff');
$wantsJson = isset($_SERVER['HTTP_ACCEPT']) && strpos($_SERVER['HTTP_ACCEPT'], 'application/json') !== false;

function respond($ok, $msg, $wantsJson, $thanks) {
    if ($wantsJson) {
        header('Content-Type: application/json; charset=utf-8');
        http_response_code($ok ? 200 : 400);
        echo json_encode(['ok' => $ok, 'message' => $msg], JSON_UNESCAPED_UNICODE);
    } else {
        header('Location: ' . ($ok ? $thanks : '/ua/contacts/'), true, 303);
    }
    exit;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    respond(false, 'Method not allowed', $wantsJson, $CONFIG['thanks']);
}

$clean = function ($key, $max = 500) {
    $v = isset($_POST[$key]) ? (string) $_POST[$key] : '';
    $v = trim(strip_tags($v));
    $v = preg_replace('/[\r\n]+/', ' ', $v);
    return mb_substr($v, 0, $max);
};

// honeypot
if ($clean('website') !== '') {
    respond(true, 'ok', $wantsJson, $CONFIG['thanks']);
}

$name    = $clean('name', 80);
$phone   = $clean('phone', 30);
$message = isset($_POST['message']) ? mb_substr(trim(strip_tags((string) $_POST['message'])), 0, 2000) : '';
$context = $clean('context', 200);
$page    = $clean('page', 400);

$digits = preg_replace('/\D+/', '', $phone);
if (strlen($digits) < 10 || strlen($digits) > 13) {
    respond(false, 'Вкажіть коректний номер телефону', $wantsJson, $CONFIG['thanks']);
}

// simple rate limit per IP (5 requests / 10 min)
$ip = $_SERVER['REMOTE_ADDR'] ?? '0';
$bucket = sys_get_temp_dir() . '/mt_lead_' . md5($ip);
$hits = array_filter(@json_decode(@file_get_contents($bucket), true) ?: [], function ($t) { return $t > time() - 600; });
if (count($hits) >= 5) {
    respond(false, 'Забагато запитів. Будь ласка, зателефонуйте нам.', $wantsJson, $CONFIG['thanks']);
}
$hits[] = time();
@file_put_contents($bucket, json_encode(array_values($hits)));

$lines = [
    'Нова заявка з сайту mebletaranko.ua',
    '',
    "Ім'я: " . ($name ?: '—'),
    'Телефон: ' . $phone,
    'Запит: ' . ($context ?: '—'),
    'Коментар: ' . ($message ?: '—'),
    'Сторінка: ' . ($page ?: '—'),
    'Дата: ' . date('d.m.Y H:i'),
];
$text = implode("\n", $lines);

$sent = false;
$subject = '=?UTF-8?B?' . base64_encode('Заявка з сайту: ' . ($context ?: $phone)) . '?=';
$headers = [
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'From: Meble Taranko <' . $CONFIG['from'] . '>',
];
if (function_exists('mail')) {
    $sent = @mail($CONFIG['to'], $subject, $text, implode("\r\n", $headers));
}

if ($CONFIG['tg_token'] && $CONFIG['tg_chat']) {
    $ctx = stream_context_create(['http' => [
        'method' => 'POST',
        'header' => 'Content-Type: application/x-www-form-urlencoded',
        'content' => http_build_query(['chat_id' => $CONFIG['tg_chat'], 'text' => $text]),
        'timeout' => 8,
    ]]);
    $res = @file_get_contents('https://api.telegram.org/bot' . $CONFIG['tg_token'] . '/sendMessage', false, $ctx);
    $sent = $sent || ($res && strpos($res, '"ok":true') !== false);
}

respond($sent, $sent ? 'ok' : 'send failed', $wantsJson, $CONFIG['thanks']);

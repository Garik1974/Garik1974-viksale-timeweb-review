# Рецепт интеграции; это не замена host full-board.php

Native `vsFullBoardMailReady()` требует `mail.enabled === true` и `mail.send`
типа Closure. `vsFullBoardMail()` передаёт четыре аргумента и принимает только
строгое true. Новый файл соответствует этой сигнатуре, но разрешает только
`customer_login`; отправка `staff_login` этим этапом не включается.

В будущем проверенном загрузчике `config/full-board.php` вставка делается после
получения эффективного массива, до его return. `$existingConfig` ниже означает
именно уже существующий массив — имя переменной демонстрационное. Рецепт не
утверждает точное содержимое или before SHA хостового загрузчика.

```php
$qa68CustomerLoginMail = require dirname(__DIR__)
    . '/private/customer-mail/CustomerLoginMail.php';
if (!$qa68CustomerLoginMail instanceof Closure) {
    throw new RuntimeException('CUSTOMER_MAIL_CALLBACK_REQUIRED');
}
$existingConfig['mail'] = [
    'enabled' => true,
    'send' => $qa68CustomerLoginMail,
];
unset($qa68CustomerLoginMail);
```

Это не standalone-файл для копирования на хост. Конкретный patch должен
сохранить прочие значения массива, включая ключи, DB mappings и security policy.
Перед включением сверяются точные before/after пины загрузчика и новый файл
по manifest, его обычный тип, владелец, права и положение вне public_html.
Неизученная прежняя mail-секция не замещается без проверки её назначения.

Откат возвращает точные прежние байты загрузчика из резервной копии, отключая
эту привязку. Только затем рассматривается удаление нового файла, причём
исключительно по условиям `rollback-plan.json`. Данный пакет не содержит
секретного загрузчика или его резервной копии.

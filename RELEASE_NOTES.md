# Tarkov Navigator v0.3.5 — надёжная проверка обновлений / Update notification fix

## Что нового
- Проверка обновлений начинается через 0,75 секунды после запуска интерфейса и не блокирует его.
- При временной ошибке сети выполняются повторные попытки через 30 и 120 секунд.
- Если открыта карта или дерево заданий, уведомление тоже показывается. Если приложение в фоне или открыто модальное окно, уведомление ждёт возвращения в Navigator.
- Настройки автоматической проверки, бета-версий и пропуска релиза сохранены. Ручная проверка по-прежнему доступна.

При переходе на v0.3.5 из предыдущей версии при необходимости нажмите «Проверить обновления» вручную. Прогресс хранится отдельно. Файлы установщика и обновления не имеют независимой цифровой подписи: проверяйте SHA-256 и источник. Неофициальный некоммерческий проект.

## English
Early asynchronous startup update check, bounded retries after temporary errors, and deferred notification when returning to any Navigator window. Automatic opt-out and skipped releases are respected; manual checks remain available. No game interaction or persistent updater process. Existing progress is preserved.

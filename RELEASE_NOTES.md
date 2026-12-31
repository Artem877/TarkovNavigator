# Tarkov Navigator v0.3.12 — массовое пополнение фото ориентиров

- 202 уникальных квеста с подтверждёнными галереями и 1 028 ссылками на изображения на дату аудита; ещё 23 записи каталога проверяются только при открытии. 196 подтверждённых показов в PvP, 199 в PvE, 190 в UNTAR Control (одинаковые ID пересекаются между режимами). [Аудит](https://github.com/Artem877/TarkovNavigator/blob/main/PHOTO_AUDIT_2027-01-01.md).
- Скриншоты и схемы появляются прямо в карточке, даже если у задания нет отдельного подробного прохождения. Варианты заданий перепроверяются по точным ID и совпадению условий режима; сохранены русские подписи предыдущих шести квестов, новые подписи источника могут быть на английском.
- Фото загружаются по мере открытия заданий, без фонового перебора сайта. Нужен интернет; при недоступности внешнего источника сохраняются офлайн-карта, описание и ссылки. При HTTP 429 запросы приостанавливаются.
- Игра, квестовые условия, сохранения, карты и независимые профили не меняются. Сторонние файлы изображений не включены в установщик. Штатное обновление сохраняет предыдущие данные; установщик не подписан, проверяйте SHA-256 и источник.

## English
202 distinct confirmed quest galleries containing 1,028 source-image references at audit time, and 23 additional on-demand candidates. The selected quest's exact ID and source attribution are validated before displaying inline thumbnails. Existing curated and local attachments remain unchanged; game-mode conditions, catalogues, maps and independent profile progress are preserved. Internet access required; offline fallback and rate-limit backoff. No external gameplay images are bundled.

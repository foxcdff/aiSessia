# AI_LOG - журнал разработки

| № | Задача | Результат | Как проверено | Что исправлено | История |
|---|---|---|---|---|---|
| 1 | Разобрать требования и выбрать архитектуру | Зафиксирован вариант автосервиса, React/Django/MySQL в `SPEC.md` и `PLAN.md` | Сверка `docs/SPEC.md` с требованиями СРС | Уточнены полуоткрытые интервалы бронирования | `aider.chat.history.md` (сессия 1) |
| 2 | Спроектировать сущности БД | Созданы 7 моделей (`User`, `Service`, `MechanicProfile`, `Vehicle`, `Booking`, `RefreshSession`, `AuditLog`) и миграция `0001_initial` | `python manage.py makemigrations --check` и `migrate` на MySQL 8 | Добавлены составные индексы по `(mechanic, start_at, end_at)` | `aider.chat.history.md` (сессия 1) |
| 3 | Подготовить окружение | Добавлены `requirements.txt`, `.env.example`, `docker-compose.yml` и Windows-скрипты | Запуск MySQL 8.4 в Docker и проверка подключения Django | Добавлен `01-grants.sql` для тестовой БД Django | `aider.chat.history.md` (сессии 1, 4) |
| 4 | Реализовать JWT login/register/refresh/logout | Добавлены эндпоинты и хранение SHA-256 хеша refresh-токена в `RefreshSession` | Тест `test_logout_revokes_refresh_session` (`200 -> 204 -> 401`) | Проверено хранение секрета только в `.env` | `aider.chat.history.md` (сессия 1) |
| 5 | Реализовать каталог услуг | Добавлен `ServiceViewSet` с поиском `search`, фильтром `category` и серверной пагинацией | Запросы `GET /api/services/` и `test_service_duration_must_be_positive` | Добавлена валидация `duration_minutes >= 1` | `aider.chat.history.md` (сессия 1) |
| 6 | Реализовать автомобили клиента | Добавлен `VehicleViewSet` с фильтрацией `queryset` по `owner=request.user` | Тест `test_mechanic_cannot_create_client_vehicle` | Добавлен permission-класс `IsClientOrAdmin` | `aider.chat.history.md` (сессия 1) |
| 7 | Реализовать защиту от двойного бронирования | `create_booking` блокирует строку механика через `select_for_update()` внутри `transaction.atomic()` | `TransactionTestCase` и скрипт `concurrent_booking.py` (1×201, 9×409) | Исправлена передача `mechanic_id` вместо объекта `mechanic` | `aider.chat.history.md` (сессия 1) |
| 8 | Реализовать переходы статусов и аудит | Централизован словарь `ALLOWED_TRANSITIONS`, запись в `AuditLog` в одной транзакции | Тесты переходов статусов и `AuditLogSerializer` | Объявлено поле `booking_id` в `AuditLogSerializer` | `aider.chat.history.md` (сессия 1) |
| 9 | Реализовать SQL-отчёт в CSV | Добавлен параметризованный `LEFT JOIN` с датами в `ON` и выгрузкой CSV | Выгрузка `/api/admin/report.csv` за период с услугами без записей | Проверена кодировка UTF-8 BOM для корректного открытия в Excel | `aider.chat.history.md` (сессия 2) |
| 10 | Создать демо-данные | Команда `seed_demo` создаёт 3 роли, 20 услуг, 1 авто и 30 броней | `python manage.py seed_demo` и повторный идемпотентный запуск | Разделены 25 исторических и 5 предстоящих записей | `aider.chat.history.md` (сессия 2) |
| 11 | Реализовать React-интерфейс | Реализованы кабинеты клиента, механика и администратора, автообновление токена | `npm run build` и проверка сценариев всех 3 ролей | Добавлены состояния loading, empty и error на каждый экран | `aider.chat.history.md` (сессия 2) |
| 12 | Провести аудит безопасности и доработать тесты | Проверены права доступа, IDOR, JWT, SQL-параметры и 23 backend-теста | `python manage.py test` и аудит в Aider | Исправлены замечания по ролям и обновлена документация | `aider.chat.history.md` (сессии 3, 4) |

## Ошибки агента, обнаруженные при проверке

1. **Механик мог создавать клиентские автомобили (`VehicleViewSet`)**
   - **Что сделал агент:** Изначально оставил стандартные права `IsAuthenticated` для всех действий в `VehicleViewSet`, из-за чего пользователь с ролью `mechanic` мог отправлять `POST /api/vehicles/`.
   - **Как обнаружено:** При проверке матрицы прав доступа из `SPEC.md`.
   - **Как исправлено:** Сначала добавлен падающий тест `test_mechanic_cannot_create_client_vehicle` (коммит `bdf7a12`), затем реализован класс прав `IsClientOrAdmin` и применён к действиям записи в `VehicleViewSet` (коммит `888354d`).

2. **Несоответствие аргумента `mechanic_id` в `create_booking` и отсутствие валидации длительности услуги**
   - **Что сделал агент:** В `BookingViewSet.create` передавался объект `mechanic` вместо `mechanic_id`, а `ServiceSerializer` пропускал `duration_minutes = 0`.
   - **Как обнаружено:** При проверке сигнатуры сервисной функции и граничных условий расчёта `end_at = start_at + duration`.
   - **Как исправлено:** Вызов исправлен на `mechanic_id=data['mechanic'].id`; для длительности добавлен регрессионный тест `test_service_duration_must_be_positive` и валидатор `validate_duration_minutes` (коммит `8e8b5ca`).

3. **Ошибка сериализации `booking_id` в `AuditLogSerializer`**
   - **Что сделал агент:** Указал `booking_id` в `Meta.fields` модели `AuditLog` без явного объявления поля в сериализаторе, что приводило к ошибке при обращении к `/api/admin/audit/`.
   - **Как обнаружено:** При тестировании эндпоинта журнала действий администратора.
   - **Как исправлено:** Добавлено явное поле `booking_id = serializers.IntegerField(read_only=True, allow_null=True)` в `AuditLogSerializer`.

## Изменения конфигурации агента (`AGENTS.md`)

- `cabfc82` — базовые инструкции проекта и запрет на неподтверждённые результаты тестов;
- `cd37dca` — обязательная блокировка строки механика через `select_for_update()` первым запросом в транзакции;
- `607c8ef` — запрет доверять `user_id` из запроса и обязательная фильтрация `queryset` по владельцу;
- `02ac4f8` — требование проверять конкурентное бронирование на MySQL 8/InnoDB и сохранять аудит в одной транзакции со статусом.

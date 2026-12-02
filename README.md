# AutoService Booking

Веб-приложение для записи автомобилей в автосервис. Стек: React + Django REST Framework + MySQL + JWT.

## Требования
- Python 3.11+, Node.js 20+, MySQL 8+
- Docker Desktop (необязательно, но проще для MySQL)

## Быстрый запуск backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# заполнить параметры MySQL в .env
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Быстрый запуск frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend: http://localhost:5173, API: http://localhost:8000/api.

## Демо-учётные записи
После `python manage.py seed_demo`:
- клиент: `client@example.com` / `Client123!`
- механик: `mechanic@example.com` / `Mechanic123!`
- администратор: `admin@example.com` / `Admin123!`

Смените пароли перед публикацией проекта. Секреты не хранить в Git.

## Проверки
```bash
cd backend
python manage.py test
```
Конкурентный тест должен выполняться на MySQL 8 InnoDB. SQLite не подтверждает корректность `SELECT FOR UPDATE`.

## Скрипт конкурентной проверки
После запуска backend и создания demo-данных:
```bash
python scripts/concurrent_booking.py --api http://127.0.0.1:8000 --token YOUR_ACCESS_TOKEN --mechanic 1 --service 1 --vehicle 1 --start 2030-01-10T10:00:00+05:00
```
Ожидаемый результат для 10 одновременных запросов с одним механиком и одинаковым временем: одна бронь создана (201), остальные получают конфликт (409).

## Статус разработки
См. `docs/PLAN.md`, `docs/AI_LOG.md` и `docs/AI_REVIEW.md`. Записи о реальных сессиях агента и проверках нужно дополнять по мере выполнения; реконструированные примеры не выдаются за исходные логи агента.

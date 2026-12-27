# HelpDesk

Система заявок в техническую поддержку на Django.

## Возможности

- Роли: сотрудник, IT-специалист, менеджер, администратор
- Заявки: категории, приоритеты, статусы, сроки
- Комментарии (в том числе внутренние) и вложения до 10 МБ
- История изменения статусов
- Дашборд менеджера, поиск и фильтры
- Доступ по ролям: сотрудник видит только свои заявки

## Технологии

Python, Django 5.2, SQLite, Bootstrap 5

## Запуск (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Сайт: http://127.0.0.1:8000

## Тесты

```powershell
python manage.py test
```

## Планы

- Уведомления
- Telegram-бот
- PostgreSQL и Docker

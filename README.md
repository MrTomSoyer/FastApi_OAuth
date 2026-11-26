# Fast API OAuth

## Документация по проекту

Для запуска проекта необходимо:
- Создание контейнеров
```bash
docker compose up --build -d
```
- Заполняем БД тестовыми данными
```bash
python app/scripts.py
```

- Запускаем FastApi сервер
```bash
uv run fastapi dev
```

- Переходим на http://127.0.0.1:8000/docs и выполням запросы
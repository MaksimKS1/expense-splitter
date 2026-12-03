# Expense Splitter — Распределение общих расходов

Серверное веб-приложение на FastAPI для учёта совместных расходов, расчёта балансов участников и минимизации числа взаиморасчётов.

## Локальный запуск (Python)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Приложение будет доступно по адресу `http://127.0.0.1:8000`.

## Запуск тестов

```powershell
pytest -v
```

## Запуск в Docker

```powershell
docker build -t expense-splitter:local .
docker run --rm -p 8000:8000 expense-splitter:local
```

## CI/CD
��������� GitHub Actions ��� ������, GitHub Pages � ���������� Docker-������ � GHCR.

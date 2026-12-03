Шаг 1. Открыть cmd в папке проекта
Шаг 2. Создать .venv

    python -m venv .venv

Шаг 3. Активировать виртуальное окружение

    .venv\Scripts\activate.bat

Шаг 4. Установить зависимости

   pip install -r requirements.txt

Шаг 5. Тесты

    python -m pytest test_maze_.py -v

Шаг 6. Линтер

    python -m pylint maze.py --rcfile=.pylintrc

Шаг 8. Генерация

    python maze.py generate 10 10 --seed 42 --text maze.txt --image maze.png --gif maze.gif --solve

    python maze.py solve maze.txt --image solved.png
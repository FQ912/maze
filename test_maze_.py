"""Минимальные тесты генерации и решения лабиринта."""
import pytest

from maze import Maze


@pytest.mark.parametrize("height,width", [(1, 1), (5, 5), (10, 8)])
def test_generate_dimensions(height: int, width: int) -> None:
    """Генерация создаёт лабиринт нужных размеров с открытыми старт/финиш."""
    maze = Maze(height, width, seed=42)
    assert len(maze.list_maze) == 2 * height + 1
    assert len(maze.list_maze[0]) == 2 * width + 1
    assert maze.list_maze[1][1] == Maze.PASS
    assert maze.list_maze[2 * height - 1][2 * width - 1] == Maze.PASS


@pytest.mark.parametrize("height,width", [(1, 1), (5, 5), (10, 8)])
def test_solve_path(height: int, width: int) -> None:
    """Решение находит путь от старта до финиша."""
    maze = Maze(height, width, seed=42)
    way = maze.solve_maze()
    assert way
    assert way[0] == [1, 1]
    assert way[-1] == [2 * height - 1, 2 * width - 1]


def test_generation_connected() -> None:
    """Все клетки лабиринта достижимы (Краскал даёт связный лабиринт)."""
    from collections import deque

    maze = Maze(6, 6, seed=1)
    rows, cols = len(maze.list_maze), len(maze.list_maze[0])
    seen = {(1, 1)}
    q = deque([(1, 1)])
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < rows
                and 0 <= nc < cols
                and (nr, nc) not in seen
                and maze.list_maze[nr][nc] == Maze.PASS
            ):
                seen.add((nr, nc))
                q.append((nr, nc))
    cells = {(r, c) for r in range(1, rows, 2) for c in range(1, cols, 2)}
    assert cells.issubset(seen)


def test_text_roundtrip(tmp_path) -> None:
    """Сохранение и загрузка текстового лабиринта."""
    import os
    maze = Maze(4, 5, seed=1)
    path = os.path.join(tmp_path, "maze.txt")
    maze.save_text(path)
    restored = Maze.load_text(path)
    assert restored.height == maze.height
    assert restored.width == maze.width
    assert restored.solve_maze()


def test_image_roundtrip(tmp_path) -> None:
    """Сохранение и загрузка лабиринта из изображения."""
    import os
    maze = Maze(4, 4, seed=3)
    path = os.path.join(tmp_path, "maze.png")
    maze.save_image(path, cell_size=10)
    restored = Maze.load_image(path, cell_size=10)
    assert restored.height == maze.height
    assert restored.width == maze.width
    assert restored.solve_maze()
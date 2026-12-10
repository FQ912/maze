"""Модуль генерации и решения лабиринтов.

Реализованы:
- генерация лабиринта алгоритмом Краскала (union-find);
- решение лабиринта поиском в ширину (BFS);
- сохранение/загрузка лабиринта в текстовом формате;
- генерация изображения лабиринта и пути;
- загрузка лабиринта из изображения;
- создание GIF-анимации построения и решения.

Представление лабиринта: двумерный массив строк.
"0" — стена, "1" — проход.
Размер массива: (2*height + 1) x (2*width + 1).
Клетки лабиринта находятся в нечётных строках и столбцах.
Начальная точка — (1, 1), конечная — (2*height-1, 2*width-1).
"""

from __future__ import annotations

import argparse
import random
from collections import deque
from math import gcd
from typing import Iterable, List, Optional, Tuple

from PIL import Image, ImageDraw


Cell = Tuple[int, int]


class Maze:
    """Класс лабиринта.

    Attributes:
        height: количество клеток по вертикали.
        width: количество клеток по горизонтали.
        list_maze: двумерный массив строк ("0"/"1").
        list_way: список координат [row, col] пути от старта до финиша.
        seed: зерно для генератора случайных чисел.
    """

    WALL = "0"
    PASS = "1"

    def __init__(
        self,
        height: int,
        width: int,
        seed: Optional[int] = None,
    ) -> None:
        """Инициализирует лабиринт заданных размеров и генерирует его.

        Args:
            height: число клеток по вертикали (>= 1).
            width: число клеток по горизонтали (>= 1).
            seed: зерно генератора случайных чисел (для воспроизводимости).
        """
        if height < 1 or width < 1:
            raise ValueError("Размеры лабиринта должны быть положительными")
        self.height = height
        self.width = width
        self.seed = seed
        self.list_maze: List[List[str]] = []
        self.list_way: List[List[int]] = []
        self.generate_maze()

    # ------------------------------------------------------------------
    # Генерация (Краскал, разложен по шагам для тестируемости)
    # ------------------------------------------------------------------

    def init_base_data(self) -> List[List[str]]:
        """Создаёт базовую сетку со стенами и открытыми клетками.

        Returns:
            Двумерный массив (2*height+1) x (2*width+1),
            где нечётные строки/столбцы — открытые клетки.
        """
        rows = 2 * self.height + 1
        cols = 2 * self.width + 1
        grid = [[self.WALL] * cols for _ in range(rows)]
        for r in range(1, rows, 2):
            for c in range(1, cols, 2):
                grid[r][c] = self.PASS
        return grid

    def build_right_walls(self, grid: List[List[str]]) -> List[List[str]]:
        """Шаг генерации: подготовка (здесь — без изменений).

        Args:
            grid: текущая сетка.

        Returns:
            Та же сетка.
        """
        # pylint: disable=unused-argument
        return grid

    def build_bottom_walls(self, grid: List[List[str]]) -> List[List[str]]:
        """Шаг генерации: подготовка (здесь — без изменений).

        Args:
            grid: текущая сетка.

        Returns:
            Та же сетка.
        """
        # pylint: disable=unused-argument
        return grid

    def check_walls(self, grid: List[List[str]]) -> List[List[str]]:
        """Генерирует лабиринт алгоритмом Краскала (union-find).

        Каждая клетка — вершина; все возможные рёбра (между соседними
        клетками) перемешиваются, затем добавляются, если соединяют
        разные компоненты связности.

        Args:
            grid: базовая сетка из init_base_data.

        Returns:
            Сетка сгенерированного лабиринта.
        """
        # pylint: disable=too-many-locals
        rng = random.Random(self.seed)
        parent: dict[Cell, Cell] = {}

        def find(x: Cell) -> Cell:
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: Cell, b: Cell) -> bool:
            ra, rb = find(a), find(b)
            if ra == rb:
                return False
            parent[ra] = rb
            return True

        cells: List[Cell] = [
            (r, c)
            for r in range(1, 2 * self.height, 2)
            for c in range(1, 2 * self.width, 2)
        ]
        for cell in cells:
            find(cell)

        edges: List[Tuple[Cell, Cell, int, int]] = []
        for r, c in cells:
            for dr, dc in ((0, 2), (2, 0)):
                nr, nc = r + dr, c + dc
                if 1 <= nr < 2 * self.height + 1 and 1 <= nc < 2 * self.width + 1:
                    wr, wc = r + dr // 2, c + dc // 2
                    edges.append(((r, c), (nr, nc), wr, wc))
        rng.shuffle(edges)

        for a, b, wr, wc in edges:
            if union(a, b):
                grid[wr][wc] = self.PASS
        return grid

    def generate_maze(self) -> List[List[str]]:
        """Генерирует лабиринт, разложенный по шагам.

        Порядок: init_base_data, затем для каждой строки лабиринта
        выполняются build_right_walls -> build_bottom_walls -> check_walls.
        Итог сохраняется в self.list_maze.

        Returns:
            Двумерный массив строк — представление лабиринта.
        """
        grid = self.init_base_data()
        for _ in range(self.height):
            grid = self.build_right_walls(grid)
            grid = self.build_bottom_walls(grid)
            grid = self.check_walls(grid)
        self.list_maze = grid
        return grid

    # ------------------------------------------------------------------
    # Решение (BFS)
    # ------------------------------------------------------------------

    @property
    def start(self) -> Cell:
        """Стартовая клетка лабиринта."""
        return (1, 1)

    @property
    def finish(self) -> Cell:
        """Финишная клетка лабиринта."""
        return (2 * self.height - 1, 2 * self.width - 1)

    def solve_maze(self) -> List[List[int]]:
        """Находит путь от старта до финиша поиском в ширину (BFS).

        Returns:
            Список координат [row, col] от старта до финиша,
            либо пустой список, если пути нет.
        """
        # pylint: disable=too-many-locals
        start = self.start
        finish = self.finish
        rows = len(self.list_maze)
        cols = len(self.list_maze[0])

        for r, c in (start, finish):
            if not (0 <= r < rows and 0 <= c < cols):
                self.list_way = []
                return self.list_way
            if self.list_maze[r][c] != self.PASS:
                self.list_way = []
                return self.list_way

        prev: dict[Cell, Optional[Cell]] = {start: None}
        queue: deque[Cell] = deque([start])
        found = False

        while queue:
            cur = queue.popleft()
            if cur == finish:
                found = True
                break
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = cur[0] + dr, cur[1] + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    if self.list_maze[nr][nc] == self.PASS and (nr, nc) not in prev:
                        prev[(nr, nc)] = cur
                        queue.append((nr, nc))

        if not found:
            self.list_way = []
            return self.list_way

        path: List[Cell] = []
        node: Optional[Cell] = finish
        while node is not None:
            path.append(node)
            node = prev[node]
        path.reverse()
        self.list_way = [[r, c] for r, c in path]
        return self.list_way

    # ------------------------------------------------------------------
    # Текстовый формат
    # ------------------------------------------------------------------

    @classmethod
    def from_text(cls, text: str) -> "Maze":
        """Создаёт лабиринт из текстового представления (без генерации).

        Args:
            text: строки из символов "0"/"1", разделённые переводом строки.

        Returns:
            Экземпляр Maze с заполненным list_maze.

        Raises:
            ValueError: если текст пуст, строки разной длины, размеры чётные,
                слишком малы или стартовая/финишная клетки закрыты.
        """
        lines = [line for line in text.strip().splitlines() if line]
        if not lines:
            raise ValueError("Пустой текстовый лабиринт")

        grid = [list(line) for line in lines]
        rows, cols = len(grid), len(grid[0])

        if any(len(row) != cols for row in grid):
            raise ValueError("Строки лабиринта разной длины")
        if rows % 2 != 1 or cols % 2 != 1:
            raise ValueError(
                f"Размеры лабиринта должны быть нечётными, получено {rows}x{cols}"
            )
        if rows < 3 or cols < 3:
            raise ValueError(
                f"Минимальный размер лабиринта 3x3, получено {rows}x{cols}"
            )

        height = (rows - 1) // 2
        width = (cols - 1) // 2

        if grid[1][1] != cls.PASS:
            raise ValueError("Стартовая клетка (1, 1) закрыта")

        finish_r, finish_c = 2 * height - 1, 2 * width - 1
        if grid[finish_r][finish_c] != cls.PASS:
            raise ValueError(
                f"Финишная клетка ({finish_r}, {finish_c}) закрыта"
            )

        obj = cls.__new__(cls)
        obj.height = height
        obj.width = width
        obj.seed = None
        obj.list_maze = [list(row) for row in grid]
        obj.list_way = []
        return obj

    def to_text(self) -> str:
        """Возвращает текстовое представление лабиринта.

        Внешние стены открываются для входа и выхода, кроме лабиринта 1x1
        (у него одна клетка, и вход/выход не имеют смысла).

        Returns:
            Строки лабиринта, разделённые переводом строки.
        """
        grid = [row[:] for row in self.list_maze]
        if self.height > 1 or self.width > 1:
            grid[0][1] = self.PASS
            grid[-1][-2] = self.PASS
        return "\n".join("".join(row) for row in grid)

    def save_text(self, path: str) -> None:
        """Сохраняет лабиринт в текстовый файл.

        Args:
            path: путь к файлу.
        """
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.to_text())

    @classmethod
    def load_text(cls, path: str) -> "Maze":
        """Загружает лабиринт из текстового файла.

        Args:
            path: путь к файлу.

        Returns:
            Экземпляр Maze.
        """
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_text(fh.read())

    # ------------------------------------------------------------------
    # Изображения
    # ------------------------------------------------------------------

    def save_image(
        self,
        path: str,
        cell_size: int = 20,
        show_way: bool = False,
        wall_color: Tuple[int, int, int] = (0, 0, 0),
        pass_color: Tuple[int, int, int] = (255, 255, 255),
        way_color: Tuple[int, int, int] = (255, 0, 0),
    ) -> None:
        """Сохраняет лабиринт (и, опционально, путь) в изображение.

        Args:
            path: путь к файлу (.png/.jpg).
            cell_size: размер клетки в пикселях.
            show_way: рисовать ли путь.
            wall_color: цвет стен.
            pass_color: цвет проходов.
            way_color: цвет пути.
        """
        # pylint: disable=too-many-arguments,too-many-positional-arguments
        rows = len(self.list_maze)
        cols = len(self.list_maze[0])
        img = Image.new(
            "RGB", (cols * cell_size, rows * cell_size), pass_color
        )
        draw = ImageDraw.Draw(img)
        for r in range(rows):
            for c in range(cols):
                if self.list_maze[r][c] == self.WALL:
                    x0, y0 = c * cell_size, r * cell_size
                    draw.rectangle(
                        [x0, y0, x0 + cell_size - 1, y0 + cell_size - 1],
                        fill=wall_color,
                    )

        # Рисуем внешний вход и выход поверх стен (кроме 1x1)
        if self.height > 1 or self.width > 1:
            draw.rectangle(
                [1 * cell_size, 0, 2 * cell_size - 1, cell_size - 1],
                fill=pass_color,
            )
            draw.rectangle(
                [
                    (cols - 2) * cell_size,
                    (rows - 1) * cell_size,
                    (cols - 1) * cell_size - 1,
                    rows * cell_size - 1,
                ],
                fill=pass_color,
            )

        if show_way and self.list_way:
            for r, c in self.list_way:
                x0, y0 = c * cell_size, r * cell_size
                draw.rectangle(
                    [
                        x0 + cell_size // 4,
                        y0 + cell_size // 4,
                        x0 + 3 * cell_size // 4,
                        y0 + 3 * cell_size // 4,
                    ],
                    fill=way_color,
                )
        img.save(path)

    @staticmethod
    def _detect_cell_size(px, width: int, height: int) -> int:
        """Определяет размер клетки по длинам серий одинаковых пикселей.

        Args:
            px: загруженные пиксели изображения (img.load()).
            width: ширина изображения.
            height: высота изображения.

        Returns:
            Размер клетки в пикселях (>= 1).
        """
        g = 0
        for y in range(height):
            cur = px[0, y]
            cnt = 1
            for x in range(1, width):
                if px[x, y] == cur:
                    cnt += 1
                else:
                    g = gcd(g, cnt) if g else cnt
                    cur = px[x, y]
                    cnt = 1
            g = gcd(g, cnt) if g else cnt
        gv = 0
        for x in range(width):
            cur = px[x, 0]
            cnt = 1
            for y in range(1, height):
                if px[x, y] == cur:
                    cnt += 1
                else:
                    gv = gcd(gv, cnt) if gv else cnt
                    cur = px[x, y]
                    cnt = 1
            gv = gcd(gv, cnt) if gv else cnt
        size = gcd(g, gv) if g and gv else max(g, gv)
        return max(1, size)

    @classmethod
    def load_image(
        cls,
        path: str,
        threshold: int = 128,
        cell_size: Optional[int] = None,
    ) -> "Maze":
        """Загружает лабиринт из изображения.

        Тёмные пиксели считаются стенами, светлые — проходами.

        Args:
            path: путь к изображению.
            threshold: порог яркости (0-255).
            cell_size: размер клетки в пикселях. Если None — определяется
                автоматически по длинам серий одинаковых пикселей.

        Returns:
            Экземпляр Maze.
        """
        # pylint: disable=too-many-locals
        img = Image.open(path).convert("L")
        w, h = img.size
        px = img.load()

        if cell_size is None:
            cell_size = cls._detect_cell_size(px, w, h)
        cell_size = max(1, cell_size)

        cols = w // cell_size
        rows = h // cell_size
        if cols % 2 == 0:
            cols -= 1
        if rows % 2 == 0:
            rows -= 1
        if rows < 3 or cols < 3:
            raise ValueError(
                f"Не удалось определить размеры лабиринта: {rows}x{cols}"
            )

        grid: List[List[str]] = []
        for r in range(rows):
            row: List[str] = []
            for c in range(cols):
                x = c * cell_size + cell_size // 2
                y = r * cell_size + cell_size // 2
                val = px[min(x, w - 1), min(y, h - 1)]
                row.append(cls.WALL if val < threshold else cls.PASS)
            grid.append(row)
        text = "\n".join("".join(row) for row in grid)
        return cls.from_text(text)

    # ------------------------------------------------------------------
    # GIF-анимация
    # ------------------------------------------------------------------

    def save_gif(
        self,
        path: str,
        cell_size: int = 20,
        duration: int = 80,
    ) -> None:
        """Создаёт GIF-анимацию построения и решения лабиринта.

        Args:
            path: путь к .gif файлу.
            cell_size: размер клетки в пикселях.
            duration: длительность кадра в мс.
        """
        # pylint: disable=too-many-locals,too-many-branches
        rows = len(self.list_maze)
        cols = len(self.list_maze[0])
        passes = [
            (r, c)
            for r in range(rows)
            for c in range(cols)
            if self.list_maze[r][c] == self.PASS
        ]
        rng = random.Random(self.seed)
        rng.shuffle(passes)

        frames: List[Image.Image] = []

        def render(opened: set[Cell], way: Iterable[Cell]) -> Image.Image:
            img = Image.new(
                "RGB", (cols * cell_size, rows * cell_size), (255, 255, 255)
            )
            draw = ImageDraw.Draw(img)
            for r in range(rows):
                for c in range(cols):
                    if self.list_maze[r][c] == self.WALL:
                        x0, y0 = c * cell_size, r * cell_size
                        draw.rectangle(
                            [x0, y0, x0 + cell_size - 1, y0 + cell_size - 1],
                            fill=(0, 0, 0),
                        )
                    elif (r, c) not in opened:
                        x0, y0 = c * cell_size, r * cell_size
                        draw.rectangle(
                            [x0, y0, x0 + cell_size - 1, y0 + cell_size - 1],
                            fill=(200, 200, 200),
                        )
            # Внешний вход/выход (кроме 1x1)
            if self.height > 1 or self.width > 1:
                draw.rectangle(
                    [1 * cell_size, 0, 2 * cell_size - 1, cell_size - 1],
                    fill=(255, 255, 255),
                )
                draw.rectangle(
                    [
                        (cols - 2) * cell_size,
                        (rows - 1) * cell_size,
                        (cols - 1) * cell_size - 1,
                        rows * cell_size - 1,
                    ],
                    fill=(255, 255, 255),
                )
            for r, c in way:
                x0, y0 = c * cell_size, r * cell_size
                draw.rectangle(
                    [
                        x0 + cell_size // 4,
                        y0 + cell_size // 4,
                        x0 + 3 * cell_size // 4,
                        y0 + 3 * cell_size // 4,
                    ],
                    fill=(255, 0, 0),
                )
            return img

        opened: set[Cell] = set()
        step = max(1, len(passes) // 40)
        for i in range(0, len(passes), step):
            opened.update(passes[i : i + step])
            frames.append(render(opened, []))
        frames.append(render(set(passes), []))

        self.solve_maze()
        for i in range(1, len(self.list_way) + 1):
            frames.append(render(set(passes), [tuple(p) for p in self.list_way[:i]]))
        frames.append(render(set(passes), [tuple(p) for p in self.list_way]))
        if not frames:
            frames.append(render(set(passes), []))
        frames[0].save(
            path,
            save_all=True,
            append_images=frames[1:],
            duration=duration,
            loop=0,
        )


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------

def _cli() -> None:  # pragma: no cover
    """Точка входа консольной утилиты."""
    # pylint: disable=too-many-branches,too-many-statements
    parser = argparse.ArgumentParser(description="Генерация и решение лабиринта")
    sub = parser.add_subparsers(dest="cmd", required=True)

    gen = sub.add_parser("generate", help="Сгенерировать лабиринт")
    gen.add_argument("height", type=int)
    gen.add_argument("width", type=int)
    gen.add_argument("--seed", type=int, default=None)
    gen.add_argument("--text", help="путь к текстовому файлу")
    gen.add_argument("--image", help="путь к изображению (.png/.jpg)")
    gen.add_argument("--gif", help="путь к gif-анимации")
    gen.add_argument("--solve", action="store_true", help="найти и показать путь")

    sol = sub.add_parser("solve", help="Решить лабиринт из файла")
    sol.add_argument("input", help="входной текстовый файл или изображение")
    sol.add_argument("--image", help="сохранить изображение с путём")
    sol.add_argument("--text", help="сохранить путь как текст")

    args = parser.parse_args()

    if args.cmd == "generate":
        maze = Maze(args.height, args.width, seed=args.seed)
        if args.text:
            maze.save_text(args.text)
            print(f"Лабиринт сохранён в {args.text}")
        if args.image:
            if args.solve:
                way = maze.solve_maze()
                print(f"Длина пути: {len(way)}")
                maze.save_image(args.image, show_way=True)
            else:
                maze.save_image(args.image)
            print(f"Изображение сохранено в {args.image}")
        if args.gif:
            maze.save_gif(args.gif)
            print(f"GIF сохранён в {args.gif}")
        if not (args.text or args.image or args.gif):
            print(maze.to_text())
    elif args.cmd == "solve":
        try:
            if args.input.lower().endswith((".png", ".jpg", ".jpeg")):
                maze = Maze.load_image(args.input)
            else:
                maze = Maze.load_text(args.input)
        except ValueError as exc:
            print(f"Ошибка загрузки лабиринта: {exc}")
            return

        way = maze.solve_maze()
        if way:
            print(f"Путь найден, длина: {len(way)}")
            print("Путь:", way)
        else:
            print("Путь не найден (старт или финиш закрыты, либо нет прохода)")
        if args.image:
            maze.save_image(args.image, show_way=True)
            print(f"Изображение с путём сохранено в {args.image}")
        if args.text:
            maze.save_text(args.text)
            print(f"Лабиринт сохранён в {args.text}")


if __name__ == "__main__":  # pragma: no cover
    _cli()
    
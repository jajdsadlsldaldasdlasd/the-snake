"""Игра «Изгиб Питона».

Игровое поле разбито на клетки. Игрок управляет змейкой стрелками,
собирает яблоки и избегает столкновения с собственным телом.
Для запуска модуля выполните команду `python the_snake.py`.
"""

from random import choice

import pygame

SCREEN_WIDTH, SCREEN_HEIGHT = 640, 480
GRID_SIZE = 20
GRID_WIDTH = SCREEN_WIDTH // GRID_SIZE
GRID_HEIGHT = SCREEN_HEIGHT // GRID_SIZE
CENTER = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
ALL_CELLS = {
    (x * GRID_SIZE, y * GRID_SIZE)
    for x in range(GRID_WIDTH)
    for y in range(GRID_HEIGHT)
}

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)
KEY_DIRECTIONS = {
    pygame.K_UP: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_RIGHT: RIGHT,
}

BOARD_BACKGROUND_COLOR = (18, 28, 35)
BOARD_ALTERNATE_COLOR = (23, 35, 43)
APPLE_COLOR = (255, 107, 117)
APPLE_HIGHLIGHT_COLOR = (255, 188, 193)
SNAKE_COLOR = (65, 177, 143)
SNAKE_HEAD_COLOR = (137, 237, 176)
SNAKE_EYE_COLOR = (19, 49, 42)
SPEED = 8

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), 0, 32)
pygame.display.set_caption('Изгиб Питона · Управление стрелками')
clock = pygame.time.Clock()


class GameObject:
    """Базовый объект игрового поля.

    Хранит общие для змейки и яблока данные. Дочерние классы
    самостоятельно определяют цвет и способ отрисовки.

    Attributes:
        position (tuple[int, int] | None): Координаты клетки в пикселях.
        body_color (tuple[int, int, int] | None): Цвет объекта в RGB.

    Example:
        >>> GameObject().position
        (320, 240)
    """

    def __init__(self):
        """Задать начальную позицию и цвет объекта.

        Помещает объект в центр поля и оставляет цвет неопределённым.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> obj = GameObject()
            >>> obj.body_color is None
            True
        """
        self.position = CENTER
        self.body_color = None

    def draw(self):
        """Предоставить дочернему классу метод для переопределения.

        В базовом классе вызов оставляет игровое поле без изменений.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> GameObject().draw()
        """
        pass


class Apple(GameObject):
    """Яблоко, которое появляется в свободной клетке.

    При создании и после съедения выбирает случайную свободную клетку.

    Attributes:
        position (tuple[int, int] | None): Позиция яблока или None.
        body_color (tuple[int, int, int]): Цвет яблока в RGB.

    Example:
        >>> apple = Apple(occupied={CENTER})
        >>> apple.position != CENTER
        True
    """

    def __init__(self, occupied=()):
        """Задать цвет и выбрать начальное положение яблока.

        Устанавливает цвет яблока и передаёт занятые клетки методу
        randomize_position().

        Args:
            occupied (Iterable[tuple[int, int]]): Координаты занятых
                клеток. По умолчанию коллекция пуста.

        Returns:
            None.

        Example:
            >>> apple = Apple(occupied={CENTER})
        """
        super().__init__()
        self.body_color = APPLE_COLOR
        self.randomize_position(occupied)

    def randomize_position(self, occupied=()):
        """Выбрать свободную клетку или убрать яблоко при полном поле.

        Исключает занятые клетки из списка кандидатов. Если свободных
        клеток нет, сохраняет None в атрибуте position.

        Args:
            occupied (Iterable[tuple[int, int]]): Координаты занятых
                клеток. По умолчанию коллекция пуста.

        Returns:
            None. Новая позиция записывается в self.position.

        Example:
            >>> apple = Apple()
            >>> apple.randomize_position({CENTER})
            >>> apple.position in ALL_CELLS - {CENTER}
            True
        """
        free_cells = ALL_CELLS.difference(occupied)
        self.position = choice(tuple(free_cells)) if free_cells else None

    def draw(self):
        """Нарисовать яблоко с листиком и бликом.

        Рисует яблоко на поверхности screen, если позиция задана.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> Apple().draw()
        """
        if self.position is not None:
            x, y = self.position
            stem = pygame.Rect(x + 10, y + 2, 6, 4)
            pygame.draw.ellipse(screen, SNAKE_HEAD_COLOR, stem)
            pygame.draw.circle(screen, self.body_color, (x + 10, y + 11), 7)
            pygame.draw.circle(
                screen, APPLE_HIGHLIGHT_COLOR, (x + 7, y + 8), 2
            )


class Snake(GameObject):
    """Змейка, чьи сегменты перечислены от головы к хвосту.

    Использует пиксельные координаты для сегментов и пары смещений
    в клетках для направлений движения.

    Attributes:
        position (tuple[int, int]): Клетка, в которую возвращается змейка.
        body_color (tuple[int, int, int]): Цвет сегментов в RGB.
        length (int): Количество сегментов после завершения хода.
        positions (list[tuple[int, int]]): Координаты сегментов.
        direction (tuple[int, int]): Текущее направление движения.
        next_direction (tuple[int, int] | None): Отложенное направление.
        last (tuple[int, int] | None): Удалённый за текущий ход хвост.

    Example:
        >>> Snake().length
        1
    """

    def __init__(self):
        """Создать змейку в центре с начальным движением вправо.

        Задаёт цвет тела и вызывает reset() с направлением RIGHT.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> snake = Snake()
            >>> snake.direction == RIGHT
            True
        """
        super().__init__()
        self.body_color = SNAKE_COLOR
        self.reset(RIGHT)

    def update_direction(self):
        """Применить отложенный поворот.

        Переносит значение next_direction в direction и сбрасывает
        ожидающий поворот. Если поворота нет, направление сохраняется.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> snake = Snake()
            >>> snake.next_direction = UP
            >>> snake.update_direction()
            >>> snake.direction == UP
            True
        """
        if self.next_direction is not None:
            self.direction = self.next_direction
            self.next_direction = None

    def move(self):
        """Переместить змейку на клетку с переходом через край поля.

        Добавляет новую голову в начало positions. Если сегментов стало
        больше length, удаляет хвост и сохраняет его позицию в last.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> snake = Snake()
            >>> snake.move()
            >>> snake.get_head_position()
            (340, 240)
        """
        x, y = self.get_head_position()
        dx, dy = self.direction
        self.positions.insert(0, (
            (x + dx * GRID_SIZE) % SCREEN_WIDTH,
            (y + dy * GRID_SIZE) % SCREEN_HEIGHT,
        ))
        self.last = None
        if len(self.positions) > self.length:
            self.last = self.positions.pop()

    def draw(self):
        """Нарисовать каждый сегмент и глаза змейки.

        Рисует тело и голову на поверхности screen. Положение глаз
        зависит от направления движения.

        Args:
            Нет дополнительных аргументов.

        Returns:
            None.

        Example:
            >>> Snake().draw()
        """
        for position in self.positions:
            rect = pygame.Rect(position, (GRID_SIZE, GRID_SIZE))
            pygame.draw.rect(
                screen, self.body_color, rect.inflate(-2, -2), border_radius=5
            )

        head = pygame.Rect(self.get_head_position(), (GRID_SIZE, GRID_SIZE))
        pygame.draw.rect(
            screen, SNAKE_HEAD_COLOR, head.inflate(-2, -2), border_radius=6
        )
        dx, dy = self.direction
        for offset in (-4, 4):
            eye = (
                head.centerx + 4 * dx - offset * dy,
                head.centery + 4 * dy + offset * dx,
            )
            pygame.draw.circle(screen, SNAKE_EYE_COLOR, eye, 2)

    def get_head_position(self):
        """Вернуть координаты первого сегмента.

        Голова хранится первой в списке positions.

        Args:
            Нет дополнительных аргументов.

        Returns:
            tuple[int, int]: Координаты головы в пикселях.

        Example:
            >>> Snake().get_head_position()
            (320, 240)
        """
        return self.positions[0]

    def reset(self, direction=None):
        """Вернуть змейку в центр и сбросить состояние движения.

        Оставляет один сегмент и очищает ожидающий поворот и позицию
        удалённого хвоста.

        Args:
            direction (tuple[int, int] | None): Новое направление.
                При None выбирается случайное направление.

        Returns:
            None.

        Example:
            >>> snake = Snake()
            >>> snake.reset(LEFT)
            >>> snake.positions
            [(320, 240)]
        """
        self.length = 1
        self.positions = [self.position]
        self.direction = direction or choice((UP, DOWN, LEFT, RIGHT))
        self.next_direction = None
        self.last = None


def handle_keys(game_object):
    """Обработать закрытие окна и повороты стрелками.

    Читает очередь событий Pygame. Допустимый поворот сохраняет
    в next_direction. Стрелка противоположного направления игнорируется.

    Args:
        game_object (Snake): Змейка, которой управляет игрок.

    Returns:
        None.

    Raises:
        SystemExit: Игрок закрыл окно.

    Example:
        >>> snake = Snake()
        >>> pygame.event.post(pygame.event.Event(
        ...     pygame.KEYDOWN, key=pygame.K_UP))
        True
        >>> handle_keys(snake)
        >>> snake.next_direction == UP
        True
    """
    dx, dy = game_object.direction
    opposite = (-dx, -dy)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            raise SystemExit
        if event.type == pygame.KEYDOWN:
            direction = KEY_DIRECTIONS.get(event.key)
            if direction is not None and direction != opposite:
                game_object.next_direction = direction


def main():
    """Запустить игровой цикл.

    Создаёт игровое поле, змейку и яблоко. На каждом шаге обрабатывает
    ввод, обновляет координаты, проверяет столкновения и рисует кадр.

    Args:
        Нет аргументов.

    Returns:
        None. При обычном закрытии окна функция завершается
        исключением SystemExit.

    Raises:
        SystemExit: Игрок закрыл окно.

    Example:
        main()
    """
    pygame.init()
    snake = Snake()
    apple = Apple(snake.positions)
    board = screen.copy()
    board.fill(BOARD_BACKGROUND_COLOR)
    for row in range(GRID_HEIGHT):
        for column in range(row % 2, GRID_WIDTH, 2):
            cell = pygame.Rect(
                column * GRID_SIZE, row * GRID_SIZE, GRID_SIZE, GRID_SIZE
            )
            board.fill(BOARD_ALTERNATE_COLOR, cell)

    while True:
        clock.tick(SPEED)
        handle_keys(snake)

        if apple.position is not None:
            snake.update_direction()
            snake.move()
            head = snake.get_head_position()

            if head in snake.positions[1:]:
                snake.reset()
                if apple.position == snake.get_head_position():
                    apple.randomize_position(snake.positions)
            elif head == apple.position:
                snake.length += 1
                snake.positions.append(snake.last)
                snake.last = None
                apple.randomize_position(snake.positions)

        screen.blit(board, (0, 0))
        snake.draw()
        apple.draw()
        pygame.display.update()


if __name__ == '__main__':
    main()
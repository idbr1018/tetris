"""테트리스 (Python 표준 라이브러리 tkinter만 사용)

조작: ← → 이동 | ↑ 회전 | ↓ 한 칸 내리기 | Space 바로 떨어뜨리기
      P 일시정지 | R 다시 시작
"""

import random
import tkinter as tk

COLS, ROWS = 10, 20          # 게임판 크기 (칸)
CELL = 30                    # 한 칸의 크기 (픽셀)

# 블록 모양(1은 채워진 칸)과 색상
SHAPES = {
    "I": ([[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]], "#00c8e0"),
    "O": ([[1, 1], [1, 1]], "#f2c500"),
    "T": ([[0, 1, 0], [1, 1, 1], [0, 0, 0]], "#a64ddb"),
    "S": ([[0, 1, 1], [1, 1, 0], [0, 0, 0]], "#3cc45a"),
    "Z": ([[1, 1, 0], [0, 1, 1], [0, 0, 0]], "#e8484a"),
    "J": ([[1, 0, 0], [1, 1, 1], [0, 0, 0]], "#3b6fe0"),
    "L": ([[0, 0, 1], [1, 1, 1], [0, 0, 0]], "#f08a24"),
}

LINE_SCORES = {0: 0, 1: 100, 2: 300, 3: 500, 4: 800}


def rotate(matrix):
    """행렬을 시계 방향으로 90도 회전"""
    return [list(row) for row in zip(*matrix[::-1])]


class Piece:
    def __init__(self, name):
        matrix, self.color = SHAPES[name]
        self.matrix = [row[:] for row in matrix]
        self.x = (COLS - len(self.matrix[0])) // 2
        # I 블록은 첫 줄이 비어 있으므로 한 칸 위에서 시작
        self.y = -1 if name == "I" else 0

    def cells(self, matrix=None, dx=0, dy=0):
        """블록이 차지하는 게임판 좌표 목록"""
        matrix = matrix or self.matrix
        return [
            (self.x + c + dx, self.y + r + dy)
            for r, row in enumerate(matrix)
            for c, filled in enumerate(row)
            if filled
        ]


class Game:
    """게임 규칙 (화면과 분리)"""

    def __init__(self):
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.bag = []
        self.score = 0
        self.lines = 0
        self.over = False
        self.next_name = self.draw_from_bag()
        self.spawn()

    @property
    def level(self):
        return self.lines // 10 + 1

    def draw_from_bag(self):
        # 7-bag 방식: 7종이 한 번씩 섞여 나와 특정 블록이 몰리지 않음
        if not self.bag:
            self.bag = list(SHAPES)
            random.shuffle(self.bag)
        return self.bag.pop()

    def spawn(self):
        self.piece = Piece(self.next_name)
        self.next_name = self.draw_from_bag()
        if not self.fits(self.piece.cells()):
            self.over = True

    def fits(self, cells):
        return all(
            0 <= x < COLS and y < ROWS and (y < 0 or self.board[y][x] is None)
            for x, y in cells
        )

    def move(self, dx, dy):
        if self.over or not self.fits(self.piece.cells(dx=dx, dy=dy)):
            return False
        self.piece.x += dx
        self.piece.y += dy
        return True

    def turn(self):
        if self.over:
            return
        turned = rotate(self.piece.matrix)
        # 벽에 막히면 좌우로 밀어서 회전 시도
        for dx in (0, -1, 1, -2, 2):
            if self.fits(self.piece.cells(turned, dx=dx)):
                self.piece.matrix = turned
                self.piece.x += dx
                return

    def step(self):
        """한 칸 낙하. 더 내려갈 수 없으면 고정"""
        if not self.over and not self.move(0, 1):
            self.lock()

    def soft_drop(self):
        if self.move(0, 1):
            self.score += 1

    def hard_drop(self):
        if self.over:
            return
        while self.move(0, 1):
            self.score += 2
        self.lock()

    def ghost_cells(self):
        """블록이 떨어질 위치 (미리보기)"""
        dy = 0
        while self.fits(self.piece.cells(dy=dy + 1)):
            dy += 1
        return self.piece.cells(dy=dy)

    def lock(self):
        for x, y in self.piece.cells():
            if y < 0:  # 게임판 위에 걸친 채 고정되면 종료
                self.over = True
                return
            self.board[y][x] = self.piece.color
        self.clear_lines()
        self.spawn()

    def clear_lines(self):
        remain = [row for row in self.board if any(c is None for c in row)]
        cleared = ROWS - len(remain)
        self.score += LINE_SCORES[cleared] * self.level
        self.lines += cleared
        self.board = [[None] * COLS for _ in range(cleared)] + remain


class App:
    """화면 그리기와 키 입력"""

    def __init__(self, root):
        self.root = root
        root.title("테트리스")
        root.resizable(False, False)
        self.canvas = tk.Canvas(
            root, width=COLS * CELL + 180, height=ROWS * CELL,
            bg="#15171c", highlightthickness=0,
        )
        self.canvas.pack()
        self.timer = None
        root.bind("<Key>", self.on_key)
        self.restart()

    def restart(self):
        if self.timer:
            self.root.after_cancel(self.timer)
        self.game = Game()
        self.paused = False
        self.draw()
        self.schedule()

    def schedule(self):
        delay = max(80, 600 - (self.game.level - 1) * 50)  # 레벨이 오를수록 빨라짐
        self.timer = self.root.after(delay, self.tick)

    def tick(self):
        if not self.paused:
            self.game.step()
            self.draw()
        self.schedule()

    def on_key(self, event):
        # keycode는 한글 입력 상태에서도 Windows에서 P, R을 인식하기 위한 것
        key = event.keysym.lower()
        if key == "r" or event.keycode == 82:
            self.restart()
            return
        if key == "p" or event.keycode == 80:
            self.paused = not self.paused
        elif not self.paused:
            actions = {
                "left": lambda: self.game.move(-1, 0),
                "right": lambda: self.game.move(1, 0),
                "down": self.game.soft_drop,
                "up": self.game.turn,
                "space": self.game.hard_drop,
            }
            if key in actions:
                actions[key]()
        self.draw()

    def square(self, px, py, color, outline="#15171c"):
        self.canvas.create_rectangle(
            px, py, px + CELL, py + CELL, fill=color, outline=outline, width=2
        )

    def text(self, y, value, size=12, color="white"):
        self.canvas.create_text(
            COLS * CELL + 90, y, text=value, fill=color,
            font=("Malgun Gothic", size), justify="center",
        )

    def draw(self):
        g = self.game
        self.canvas.delete("all")

        for y in range(ROWS):
            for x in range(COLS):
                self.square(x * CELL, y * CELL, g.board[y][x] or "#22252d")

        if not g.over:
            for x, y in g.ghost_cells():
                if y >= 0:
                    self.square(x * CELL, y * CELL, "#22252d", outline=g.piece.color)
            for x, y in g.piece.cells():
                if y >= 0:
                    self.square(x * CELL, y * CELL, g.piece.color)

        self.text(30, "다음 블록")
        matrix, color = SHAPES[g.next_name]
        left = COLS * CELL + 90 - len(matrix[0]) * CELL // 2
        for r, row in enumerate(matrix):
            for c, filled in enumerate(row):
                if filled:
                    self.square(left + c * CELL, 55 + r * CELL, color)

        self.text(220, f"점수\n{g.score}", 16)
        self.text(290, f"줄\n{g.lines}", 16)
        self.text(360, f"레벨\n{g.level}", 16)
        self.text(500, "← → 이동\n↑ 회전\n↓ 내리기\nSpace 낙하\nP 일시정지\nR 다시 시작",
                  11, "#9aa0ac")

        if g.over or self.paused:
            message = "게임 오버\nR: 다시 시작" if g.over else "일시정지"
            self.canvas.create_rectangle(
                20, 250, COLS * CELL - 20, 350, fill="black", outline="white"
            )
            self.canvas.create_text(
                COLS * CELL // 2, 300, text=message, fill="white",
                font=("Malgun Gothic", 18, "bold"), justify="center",
            )


if __name__ == "__main__":
    window = tk.Tk()
    App(window)
    window.mainloop()

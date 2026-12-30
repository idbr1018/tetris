import random
import unittest

import tetris


class GameTest(unittest.TestCase):
    def setUp(self):
        random.seed(0)
        self.game = tetris.Game()

    def test_clear_two_lines(self):
        self.game.board[-1] = ["x"] * tetris.COLS
        self.game.board[-2] = ["x"] * tetris.COLS
        self.game.clear_lines()
        self.assertEqual(self.game.lines, 2)
        self.assertEqual(self.game.score, 300)
        self.assertTrue(all(c is None for row in self.game.board for c in row))

    def test_wall_blocks_movement(self):
        while self.game.move(-1, 0):
            pass
        self.assertEqual(min(x for x, _ in self.game.piece.cells()), 0)

    def test_hard_drop_locks_piece(self):
        self.game.hard_drop()
        filled = sum(c is not None for row in self.game.board for c in row)
        self.assertEqual(filled, 4)

    def test_four_rotations_restore_shape(self):
        for matrix, _ in tetris.SHAPES.values():
            turned = matrix
            for _ in range(4):
                turned = tetris.rotate(turned)
            self.assertEqual(turned, matrix)

    def test_game_ends_when_stacked(self):
        for _ in range(100):
            self.game.hard_drop()
        self.assertTrue(self.game.over)


if __name__ == "__main__":
    unittest.main()

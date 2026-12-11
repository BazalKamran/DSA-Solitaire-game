"""
tests.py - Automated Unit Tests for Klondike Solitaire (CSC200)
Run with: python tests.py
"""

import json
import os
import random
import tempfile
import unittest

from data_structures import LinkedList, Queue, Stack
from game_logic import (
    FOUNDATION_IDS, SUITS, TABLEAU_IDS, WASTE_ID, STOCK_ID,
    Card, Deck, KlondikeGame,
)


def make_game(tableau=None, waste=None, foundations=None, stock=None, draw_count=1):
    game = KlondikeGame(draw_count=draw_count, rng=random.Random(1))
    tableau, waste, foundations = tableau or [], waste or [], foundations or {}
    snap = {"stock": [], "waste": list(waste), "foundations": [[], [], [], []],
            "tableau": [[] for _ in range(7)], "face_up": {}, "score": 0, "moves": 0}
    used = set(waste)
    for suit, top_rank in foundations.items():
        ids = [Card(suit, r).card_id for r in range(1, top_rank + 1)]
        snap["foundations"][SUITS.index(suit)] = ids
        used.update(ids)
        for cid in ids: snap["face_up"][cid] = True
    for col, column in enumerate(tableau):
        for cid, up in column:
            snap["tableau"][col].append(cid)
            snap["face_up"][cid] = up
            used.add(cid)
    for cid in waste: snap["face_up"][cid] = True
    if stock is None:
        stock = [c.card_id for c in Deck().cards if c.card_id not in used]
    snap["stock"] = list(stock)
    for cid in game.cards_by_id: snap["face_up"].setdefault(cid, False)
    game.restore_snapshot(snap)
    game.undo_stack.clear()
    game.redo_stack.clear()
    return game


class TestDataStructures(unittest.TestCase):
    def test_stack_is_lifo(self):
        s = Stack()
        self.assertTrue(s.is_empty())
        for x in (1, 2, 3): s.push(x)
        self.assertEqual(s.size(), 3)
        self.assertEqual(s.peek(), 3)
        self.assertEqual([s.pop(), s.pop(), s.pop()], [3, 2, 1])
        self.assertIsNone(s.peek())
        with self.assertRaises(IndexError): s.pop()

    def test_queue_is_fifo(self):
        q = Queue()
        for x in "abc": q.enqueue(x)
        self.assertEqual(q.front(), "a")
        self.assertEqual(q.size(), 3)
        self.assertEqual([q.dequeue(), q.dequeue(), q.dequeue()], ["a", "b", "c"])
        self.assertTrue(q.is_empty())
        q.enqueue("z")
        self.assertEqual(q.dequeue(), "z")
        with self.assertRaises(IndexError): q.dequeue()

    def test_linked_list_operations(self):
        ll = LinkedList()
        for x in range(5): ll.append(x)
        self.assertEqual(ll.size(), 5)
        self.assertEqual(ll.get_last(), 4)
        self.assertEqual(list(ll.traverse()), [0, 1, 2, 3, 4])
        self.assertEqual(ll.remove_last(), 4)
        self.assertEqual(ll.split_off(2), [2, 3])
        self.assertEqual(ll.to_list(), [0, 1])
        self.assertEqual(ll.get_last(), 1)
        self.assertEqual(ll.split_off(0), [0, 1])
        self.assertTrue(ll.is_empty())
        self.assertIsNone(ll.get_last())
        ll.append(9)
        self.assertEqual(ll.to_list(), [9])


class TestDeck(unittest.TestCase):
    def test_deck_has_52_unique_cards(self):
        deck = Deck()
        self.assertEqual(deck.size(), 52)
        self.assertEqual(len({c.card_id for c in deck.cards}), 52)

    def test_shuffle_keeps_all_cards(self):
        deck = Deck()
        before = sorted(c.card_id for c in deck.cards)
        deck.shuffle(random.Random(42))
        self.assertEqual(sorted(c.card_id for c in deck.cards), before)
        self.assertNotEqual([c.card_id for c in deck.cards], [c.card_id for c in Deck().cards])

    def test_card_id_round_trip(self):
        for card in Deck().cards:
            self.assertEqual(Card.parse_id(card.card_id), (card.suit, card.rank))


class TestInitialDeal(unittest.TestCase):
    def test_deal(self):
        game = KlondikeGame(rng=random.Random(7))
        for col in range(7):
            cards = game.pile_cards(TABLEAU_IDS[col])
            self.assertEqual(len(cards), col + 1)
            self.assertTrue(cards[-1].face_up)
            self.assertTrue(all(not c.face_up for c in cards[:-1]))
        self.assertEqual(game.stock.size(), 24)
        self.assertTrue(game.waste.is_empty())
        self.assertTrue(all(f.is_empty() for f in game.foundations))
        self.assertEqual(len(game.card_location), 52)
        self.assertEqual(len(game.card_face), 52)
        self.assertEqual(sum(game.card_face.values()), 7)


class TestTableauRules(unittest.TestCase):
    def test_valid_move(self):
        game = make_game(tableau=[[("8S", True)], [("7H", True)]])
        ok, _ = game.try_move("T1", 0, "T0")
        self.assertTrue(ok)
        self.assertEqual([c.card_id for c in game.pile_cards("T0")], ["8S", "7H"])
        self.assertEqual(game.locate("7H"), ("T0", 1))

    def test_same_colour_rejected(self):
        game = make_game(tableau=[[("8S", True)], [("7C", True)]])
        ok, msg = game.try_move("T1", 0, "T0")
        self.assertFalse(ok)
        self.assertIn("needs a red 7", msg)

    def test_wrong_rank_rejected(self):
        game = make_game(tableau=[[("8S", True)], [("6H", True)], [("9H", True)]])
        self.assertFalse(game.try_move("T1", 0, "T0")[0])
        self.assertFalse(game.try_move("T2", 0, "T0")[0])

    def test_sequence_move(self):
        game = make_game(tableau=[[("9C", True)], [("2S", False), ("8D", True), ("7S", True), ("6H", True)]])
        ok, _ = game.try_move("T1", 1, "T0")
        self.assertTrue(ok)
        self.assertEqual([c.card_id for c in game.pile_cards("T0")], ["9C", "8D", "7S", "6H"])

    def test_broken_sequence_cannot_move(self):
        game = make_game(tableau=[[("9C", True)], [("8D", True), ("6S", True)]])
        self.assertFalse(game.try_move("T1", 0, "T0")[0])

    def test_face_down_card_cannot_move(self):
        game = make_game(tableau=[[("9C", True)], [("8D", False), ("3S", True)]])
        ok, msg = game.try_move("T1", 0, "T0")
        self.assertFalse(ok)
        self.assertIn("face down", msg)


class TestFoundationRules(unittest.TestCase):
    def test_ace_first(self):
        game = make_game(tableau=[[("2H", True)], [("AH", True)]])
        h = FOUNDATION_IDS[SUITS.index("H")]
        self.assertFalse(game.try_move("T0", 0, h)[0])
        self.assertTrue(game.try_move("T1", 0, h)[0])
        self.assertTrue(game.try_move("T0", 0, h)[0])

    def test_same_suit_only(self):
        game = make_game(tableau=[[("2D", True)]], foundations={"H": 1})
        ok, msg = game.try_move("T0", 0, FOUNDATION_IDS[SUITS.index("H")])
        self.assertFalse(ok)
        self.assertIn("Hearts", msg)

    def test_ascending_order(self):
        game = make_game(tableau=[[("4S", True)], [("3S", True)]], foundations={"S": 2})
        s = FOUNDATION_IDS[SUITS.index("S")]
        self.assertFalse(game.try_move("T0", 0, s)[0])
        self.assertTrue(game.try_move("T1", 0, s)[0])
        self.assertTrue(game.try_move("T0", 0, s)[0])

    def test_double_click_auto_move(self):
        game = make_game(waste=["AC"])
        ok, _ = game.auto_move_to_foundation(WASTE_ID, 0)
        self.assertTrue(ok)
        self.assertEqual(game.foundations[SUITS.index("C")].peek().card_id, "AC")


class TestCardFlipping(unittest.TestCase):
    def test_flip_after_move(self):
        game = make_game(tableau=[[("KD", False), ("5C", False), ("AS", True)]])
        ok, msg = game.try_move("T0", 2, "F0")
        self.assertTrue(ok)
        top = game.tableau[0].peek()
        self.assertEqual(top.card_id, "5C")
        self.assertTrue(top.face_up)
        self.assertTrue(game.card_face["5C"])
        self.assertFalse(game.card_face["KD"])
        self.assertIn("Revealed", msg)

    def test_flip_after_sequence_move(self):
        game = make_game(tableau=[[("9C", True)], [("2S", False), ("8D", True), ("7S", True)]])
        game.try_move("T1", 1, "T0")
        self.assertTrue(game.tableau[1].peek().face_up)


class TestStockAndWaste(unittest.TestCase):
    STOCK = ["AS", "2S", "3S", "4S", "5S"]

    def _rest_on_tableau(self):
        rest = [c.card_id for c in Deck().cards if c.card_id not in self.STOCK]
        return [[(cid, False) for cid in rest]]

    def test_draw_one(self):
        game = make_game(tableau=self._rest_on_tableau(), stock=self.STOCK, draw_count=1)
        game.draw_from_stock()
        self.assertEqual(game.waste.peek().card_id, "AS")
        self.assertTrue(game.waste.peek().face_up)
        game.draw_from_stock()
        self.assertEqual(game.waste.peek().card_id, "2S")
        self.assertEqual(game.stock.size(), 3)

    def test_draw_three(self):
        game = make_game(tableau=self._rest_on_tableau(), stock=self.STOCK, draw_count=3)
        game.draw_from_stock()
        self.assertEqual([c.card_id for c in game.pile_cards(WASTE_ID)], ["AS", "2S", "3S"])
        self.assertEqual(game.waste.peek().card_id, "3S")
        game.draw_from_stock()
        self.assertEqual(game.waste.size(), 5)
        self.assertTrue(game.stock.is_empty())

    def _check_recycle(self, draw_count):
        game = make_game(tableau=self._rest_on_tableau(), stock=self.STOCK, draw_count=draw_count)
        while not game.stock.is_empty(): game.draw_from_stock()
        first_pass = [c.card_id for c in game.pile_cards(WASTE_ID)]
        ok, _ = game.draw_from_stock()
        self.assertTrue(ok)
        self.assertTrue(game.waste.is_empty())
        self.assertEqual([c.card_id for c in game.pile_cards(STOCK_ID)], self.STOCK)
        self.assertTrue(all(not c.face_up for c in game.stock.to_list()))
        while not game.stock.is_empty(): game.draw_from_stock()
        self.assertEqual([c.card_id for c in game.pile_cards(WASTE_ID)], first_pass)

    def test_recycle_draw_one(self): self._check_recycle(1)
    def test_recycle_draw_three(self): self._check_recycle(3)

    def test_both_empty(self):
        game = make_game(tableau=self._rest_on_tableau() + [[(c, True) for c in self.STOCK]], stock=[])
        self.assertFalse(game.draw_from_stock()[0])


class TestUndoRedo(unittest.TestCase):
    def test_undo_redo_many_moves(self):
        game = KlondikeGame(draw_count=3, rng=random.Random(2026))
        states = [game.make_snapshot()]
        for _ in range(40):
            hint = game.find_hint()
            if not hint: break
            ok = game.draw_from_stock()[0] if hint["src"] == STOCK_ID else game.try_move(hint["src"], hint["index"], hint["dest"])[0]
            self.assertTrue(ok)
            states.append(game.make_snapshot())
        self.assertGreater(len(states), 10)
        for expected in reversed(states[:-1]):
            self.assertTrue(game.undo()[0])
            self.assertEqual(game.make_snapshot(), expected)
        self.assertFalse(game.undo()[0])
        for expected in states[1:]:
            self.assertTrue(game.redo()[0])
            self.assertEqual(game.make_snapshot(), expected)
        self.assertFalse(game.redo()[0])

    def test_new_move_clears_redo(self):
        game = KlondikeGame(rng=random.Random(3))
        game.draw_from_stock(); game.undo()
        self.assertTrue(game.can_redo())
        game.draw_from_stock()
        self.assertFalse(game.can_redo())

    def test_undo_restores_flip_and_score(self):
        game = make_game(tableau=[[("KD", False), ("AS", True)]])
        game.try_move("T0", 1, "F0")
        self.assertTrue(game.tableau[0].peek().face_up)
        self.assertEqual(game.score, 15)
        game.undo()
        self.assertFalse(game.cards_by_id["KD"].face_up)
        self.assertEqual(game.tableau[0].peek().card_id, "AS")
        self.assertEqual(game.score, 0)
        self.assertEqual(game.moves, 0)


class TestEmptyColumn(unittest.TestCase):
    def test_only_king(self):
        game = make_game(tableau=[[], [("QH", True)], [("KS", True), ("QD", True)]])
        ok, msg = game.try_move("T1", 0, "T0")
        self.assertFalse(ok)
        self.assertIn("King", msg)
        self.assertTrue(game.try_move("T2", 0, "T0")[0])
        self.assertEqual(game.tableau[0].size(), 2)


class TestWinDetection(unittest.TestCase):
    def test_not_won_with_51(self):
        game = make_game(foundations={"S": 13, "H": 13, "D": 13, "C": 12}, tableau=[[("KC", True)]], stock=[])
        self.assertFalse(game.is_won())
        self.assertTrue(game.try_move("T0", 0, "F3")[0])
        self.assertTrue(game.is_won())

    def test_new_game_not_won(self):
        self.assertFalse(KlondikeGame().is_won())

    def test_full_game_flow(self):
        order = [Card(s, r).card_id for s in SUITS for r in range(1, 14)]
        game = make_game(stock=order, draw_count=1)
        while not game.is_won():
            self.assertFalse(game.is_won())
            self.assertTrue(game.draw_from_stock()[0])
            self.assertTrue(game.auto_move_to_foundation(WASTE_ID, game.waste.size() - 1)[0])
        self.assertEqual(sum(f.size() for f in game.foundations), 52)


class TestExtras(unittest.TestCase):
    def test_hint_is_legal(self):
        game = KlondikeGame(rng=random.Random(5))
        hint = game.find_hint()
        self.assertIsNotNone(hint)
        if hint["src"] != STOCK_ID:
            self.assertTrue(game.try_move(hint["src"], hint["index"], hint["dest"])[0])

    def test_restart_same_deal(self):
        game = KlondikeGame(rng=random.Random(9))
        start = game.make_snapshot()
        game.draw_from_stock()
        game.restart()
        self.assertEqual(game.make_snapshot(), start)

    def test_save_and_load(self):
        game = KlondikeGame(draw_count=3, rng=random.Random(11))
        game.draw_from_stock()
        game.elapsed_seconds = 42
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "save.json")
            game.save_to_file(path)
            loaded = KlondikeGame.load_from_file(path)
        self.assertEqual(loaded.make_snapshot(), game.make_snapshot())
        self.assertEqual(loaded.draw_count, 3)
        self.assertEqual(loaded.elapsed_seconds, 42)
        self.assertTrue(loaded.can_undo())
        loaded.undo()
        self.assertEqual(loaded.stock.size(), 24)

    def test_corrupt_save_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "save.json")
            with open(path, "w", encoding="utf-8") as handle: handle.write("{ not json")
            with self.assertRaises(ValueError): KlondikeGame.load_from_file(path)
            data = KlondikeGame().to_dict()
            data["state"]["stock"].pop()
            with open(path, "w", encoding="utf-8") as handle: json.dump(data, handle)
            with self.assertRaises(ValueError): KlondikeGame.load_from_file(path)
            with self.assertRaises(FileNotFoundError): KlondikeGame.load_from_file(os.path.join(folder, "missing.json"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

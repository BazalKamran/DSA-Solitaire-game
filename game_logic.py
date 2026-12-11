

import json
import os
import random

from data_structures import LinkedList, Queue, Stack

# Constants
SUITS = ["S", "H", "D", "C"]
SUIT_SYMBOLS = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}
SUIT_NAMES = {"S": "Spades", "H": "Hearts", "D": "Diamonds", "C": "Clubs"}
RED_SUITS = ("H", "D")
RANK_LABELS = {1: "A", 11: "J", 12: "Q", 13: "K"}

STOCK_ID, WASTE_ID = "stock", "waste"
TABLEAU_IDS = [f"T{i}" for i in range(7)]
FOUNDATION_IDS = [f"F{i}" for i in range(4)]

SCORE_WASTE_TO_TABLEAU = 5
SCORE_TO_FOUNDATION = 10
SCORE_FLIP_CARD = 5
SCORE_FOUNDATION_TO_TABLEAU = -15
SCORE_RECYCLE_DRAW1 = -100
SCORE_RECYCLE_DRAW3 = -20
SAVE_VERSION = 1


def rank_label(rank):
    return RANK_LABELS.get(rank, str(rank))


class Card:
    def __init__(self, suit, rank, face_up=False):
        if suit not in SUITS or not isinstance(rank, int) or not 1 <= rank <= 13:
            raise ValueError(f"Invalid card: {rank}{suit}")
        self.suit, self.rank, self.face_up = suit, rank, face_up

    @property
    def color(self):
        return "red" if self.suit in RED_SUITS else "black"

    @property
    def card_id(self):
        return f"{rank_label(self.rank)}{self.suit}"

    @property
    def label(self):
        return f"{rank_label(self.rank)}{SUIT_SYMBOLS[self.suit]}"

    @staticmethod
    def parse_id(card_id):
        if not isinstance(card_id, str) or len(card_id) < 2:
            raise ValueError(f"Bad card id: {card_id!r}")
        suit, text = card_id[-1], card_id[:-1]
        rev = {v: k for k, v in RANK_LABELS.items()}
        rank = rev.get(text) or (int(text) if text.isdigit() and 2 <= int(text) <= 10 else None)
        if rank is None or suit not in SUITS:
            raise ValueError(f"Bad card id: {card_id!r}")
        return suit, rank

    def __repr__(self):
        return f"{self.label}{'' if self.face_up else '(down)'}"


class Deck:
    def __init__(self):
        self.cards = []
        self.create()

    def create(self):
        self.cards = [Card(s, r) for s in SUITS for r in range(1, 14)]

    def shuffle(self, rng=None):
        rng = rng or random
        for i in range(len(self.cards) - 1, 0, -1):
            j = rng.randint(0, i)
            self.cards[i], self.cards[j] = self.cards[j], self.cards[i]

    def size(self):
        return len(self.cards)


class TableauPile(LinkedList):
    def push(self, card): self.append(card)
    def pop(self): return self.remove_last()
    def peek(self): return self.get_last()


class KlondikeGame:
    def __init__(self, draw_count=1, rng=None):
        if draw_count not in (1, 3):
            raise ValueError("draw_count must be 1 or 3")
        self.draw_count, self.rng = draw_count, rng or random.Random()
        self.cards_by_id, self.piles = {}, {}
        self.card_location, self.card_face = {}, {}
        self.undo_stack, self.redo_stack = Stack(), Stack()
        self.score, self.moves, self.elapsed_seconds = 0, 0, 0
        self.initial_order = []
        self.new_game()

    def _create_empty_piles(self):
        self.stock, self.waste = Queue(), Stack()
        self.foundations = [Stack() for _ in range(4)]
        self.tableau = [TableauPile() for _ in range(7)]
        self.piles = {STOCK_ID: self.stock, WASTE_ID: self.waste}
        for i, p in enumerate(self.foundations): self.piles[FOUNDATION_IDS[i]] = p
        for i, p in enumerate(self.tableau): self.piles[TABLEAU_IDS[i]] = p

    def new_game(self, order=None):
        deck = Deck()
        if order is None:
            deck.shuffle(self.rng)
        else:
            lookup = {c.card_id: c for c in deck.cards}
            if len(order) != 52 or set(order) != set(lookup):
                raise ValueError("order must contain each of the 52 cards once")
            deck.cards = [lookup[cid] for cid in order]

        self.initial_order = [c.card_id for c in deck.cards]
        self.cards_by_id = {c.card_id: c for c in deck.cards}
        self._create_empty_piles()
        self._deal(deck)
        self.score = self.moves = self.elapsed_seconds = 0
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._update_tracking()

    def restart(self):
        self.new_game(order=list(self.initial_order))

    def _deal(self, deck):
        idx = 0
        for col in range(7):
            for row in range(col + 1):
                c = deck.cards[idx]
                idx += 1
                c.face_up = (row == col)
                self.tableau[col].push(c)
        while idx < deck.size():
            c = deck.cards[idx]
            idx += 1
            c.face_up = False
            self.stock.enqueue(c)

    def _update_tracking(self):
        self.card_location, self.card_face = {}, {}
        for pid in self.piles:
            for idx, card in enumerate(self.pile_cards(pid)):
                self.card_location[card.card_id] = (pid, idx)
                self.card_face[card.card_id] = card.face_up

    def pile_cards(self, pile_id):
        if pile_id not in self.piles:
            raise ValueError(f"Unknown pile: {pile_id!r}")
        return self.piles[pile_id].to_list()

    def locate(self, card_id):
        return self.card_location[card_id]

    @staticmethod
    def can_stack_on_tableau(moving, target):
        if target is None:
            return moving.rank == 13
        return target.face_up and moving.color != target.color and moving.rank == target.rank - 1

    def can_place_on_tableau(self, card, column):
        return self.can_stack_on_tableau(card, self.tableau[column].peek())

    def can_place_on_foundation(self, card, foundation_index):
        if card.suit != SUITS[foundation_index]:
            return False
        top = self.foundations[foundation_index].peek()
        return card.rank == 1 if top is None else card.rank == top.rank + 1

    @staticmethod
    def foundation_index_for(card):
        return SUITS.index(card.suit)

    def foundation_id_for(self, card):
        return FOUNDATION_IDS[self.foundation_index_for(card)]

    @staticmethod
    def is_valid_run(cards):
        if not cards or any(not c.face_up for c in cards):
            return False
        return all(up.color != low.color and low.rank == up.rank - 1 for up, low in zip(cards, cards[1:]))

    def get_movable_cards(self, pile_id, index):
        if pile_id == STOCK_ID: return None, "Click the stockpile to draw cards."
        if pile_id not in self.piles: return None, "That is not a pile."
        cards = self.pile_cards(pile_id)
        if not cards: return None, "That pile is empty."
        if index is None or index < 0 or index >= len(cards): return None, "There is no card there."

        if pile_id.startswith("T"):
            if not cards[index].face_up: return None, "That card is face down."
            run = cards[index:]
            return (run, "") if self.is_valid_run(run) else (None, "Only an ordered run (alternating colours) can be moved together.")
        return ([cards[-1]], "") if index == len(cards) - 1 else (None, "Only the top card of that pile can be moved.")

    def _tableau_reason(self, card, column):
        target = self.tableau[column].peek()
        if target is None: return "Only a King can be placed on an empty column."
        if target.rank == 1: return f"Nothing can be placed on {target.label}."
        need = "black" if target.color == "red" else "red"
        return f"{card.label} can't go on {target.label} ({target.label} needs a {need} {rank_label(target.rank - 1)})."

    def _foundation_reason(self, card, foundation_index):
        suit = SUITS[foundation_index]
        if card.suit != suit: return f"Only {SUIT_NAMES[suit]} go on the {SUIT_SYMBOLS[suit]} foundation."
        top = self.foundations[foundation_index].peek()
        if top is None: return f"The {SUIT_SYMBOLS[suit]} foundation must start with an Ace."
        if top.rank == 13: return f"The {SUIT_SYMBOLS[suit]} foundation is complete."
        return f"The {SUIT_SYMBOLS[suit]} foundation needs {rank_label(top.rank + 1)}{SUIT_SYMBOLS[suit]} next."

    def try_move(self, src, index, dest):
        if src == dest: return False, "The card is already in that pile."
        cards, reason = self.get_movable_cards(src, index)
        if cards is None: return False, reason

        if dest in TABLEAU_IDS:
            col = TABLEAU_IDS.index(dest)
            if not self.can_place_on_tableau(cards[0], col): return False, self._tableau_reason(cards[0], col)
        elif dest in FOUNDATION_IDS:
            f_idx = FOUNDATION_IDS.index(dest)
            if len(cards) != 1: return False, "Only one card at a time can go to a foundation."
            if not self.can_place_on_foundation(cards[0], f_idx): return False, self._foundation_reason(cards[0], f_idx)
        else:
            return False, "Cards can only be moved to the tableau or a foundation."

        snapshot = self.make_snapshot()
        moved = self.tableau[TABLEAU_IDS.index(src)].split_off(index) if src in TABLEAU_IDS else [self.piles[src].pop()]
        for c in moved: self.piles[dest].push(c)

        if dest in FOUNDATION_IDS and (src == WASTE_ID or src in TABLEAU_IDS):
            self.score += SCORE_TO_FOUNDATION
        elif dest in TABLEAU_IDS and src == WASTE_ID:
            self.score += SCORE_WASTE_TO_TABLEAU
        elif dest in TABLEAU_IDS and src in FOUNDATION_IDS:
            self.score += SCORE_FOUNDATION_TO_TABLEAU

        flipped = self._flip_top_if_needed(src)
        self.score = max(0, self.score)
        self.moves += 1
        self._record(snapshot)
        self._update_tracking()

        what = moved[0].label if len(moved) == 1 else f"{len(moved)} cards"
        msg = f"Moved {what} to {self.pile_name(dest)}."
        return True, msg + (f" Revealed {flipped.label}." if flipped else "")

    def _flip_top_if_needed(self, pile_id):
        if pile_id in TABLEAU_IDS:
            top = self.tableau[TABLEAU_IDS.index(pile_id)].peek()
            if top and not top.face_up:
                top.face_up = True
                self.score += SCORE_FLIP_CARD
                return top
        return None

    def auto_move_to_foundation(self, pile_id, index):
        cards, reason = self.get_movable_cards(pile_id, index)
        if not cards: return False, reason
        if len(cards) != 1: return False, "Only the top card of a column can go to a foundation."
        if pile_id in FOUNDATION_IDS: return False, "That card is already on a foundation."
        return self.try_move(pile_id, index, self.foundation_id_for(cards[0]))

    def draw_from_stock(self):
        if self.stock.is_empty():
            if self.waste.is_empty(): return False, "The stockpile and waste pile are both empty."
            snapshot = self.make_snapshot()
            self._recycle_waste()
            self.score = max(0, self.score + (SCORE_RECYCLE_DRAW1 if self.draw_count == 1 else SCORE_RECYCLE_DRAW3))
            self.moves += 1
            self._record(snapshot)
            self._update_tracking()
            return True, "Waste pile turned over to make a new stockpile."

        snapshot = self.make_snapshot()
        drawn = 0
        while drawn < self.draw_count and not self.stock.is_empty():
            c = self.stock.dequeue()
            c.face_up = True
            self.waste.push(c)
            drawn += 1
        self.moves += 1
        self._record(snapshot)
        self._update_tracking()
        return True, f"Drew {drawn} card{'s' if drawn != 1 else ''}."

    def _recycle_waste(self):
        temp = Stack()
        while not self.waste.is_empty(): temp.push(self.waste.pop())
        while not temp.is_empty():
            c = temp.pop()
            c.face_up = False
            self.stock.enqueue(c)

    def find_hint(self):
        waste_top = self.waste.peek()
        if waste_top and self.can_place_on_foundation(waste_top, self.foundation_index_for(waste_top)):
            return self._hint(WASTE_ID, self.waste.size() - 1, self.foundation_id_for(waste_top))
        for col, pile in enumerate(self.tableau):
            top = pile.peek()
            if top and top.face_up and self.can_place_on_foundation(top, self.foundation_index_for(top)):
                return self._hint(TABLEAU_IDS[col], pile.size() - 1, self.foundation_id_for(top))
        for col, pile in enumerate(self.tableau):
            cards = pile.to_list()
            first_up = next((i for i, c in enumerate(cards) if c.face_up), None)
            if first_up is None or (first_up == 0 and cards[first_up].rank == 13): continue
            for dest in range(7):
                if dest != col and self.can_place_on_tableau(cards[first_up], dest):
                    return self._hint(TABLEAU_IDS[col], first_up, TABLEAU_IDS[dest])
        if waste_top:
            for dest in range(7):
                if self.can_place_on_tableau(waste_top, dest):
                    return self._hint(WASTE_ID, self.waste.size() - 1, TABLEAU_IDS[dest])
        if not self.stock.is_empty(): return {"src": STOCK_ID, "index": None, "dest": None, "text": "Hint: draw from the stockpile."}
        if not self.waste.is_empty(): return {"src": STOCK_ID, "index": None, "dest": None, "text": "Hint: click the empty stockpile to recycle the waste."}
        return None

    def _hint(self, src, index, dest):
        card = self.pile_cards(src)[index]
        return {"src": src, "index": index, "dest": dest, "text": f"Hint: move {card.label} from {self.pile_name(src)} to {self.pile_name(dest)}."}

    @staticmethod
    def pile_name(pile_id):
        if pile_id in TABLEAU_IDS: return f"column {TABLEAU_IDS.index(pile_id) + 1}"
        if pile_id in FOUNDATION_IDS: return f"the {SUIT_SYMBOLS[SUITS[FOUNDATION_IDS.index(pile_id)]]} foundation"
        return "the waste pile" if pile_id == WASTE_ID else "the stockpile"

    def is_won(self):
        return sum(f.size() for f in self.foundations) == 52

    def make_snapshot(self):
        return {
            "stock": [c.card_id for c in self.stock.to_list()],
            "waste": [c.card_id for c in self.waste.to_list()],
            "foundations": [[c.card_id for c in f.to_list()] for f in self.foundations],
            "tableau": [[c.card_id for c in t.to_list()] for t in self.tableau],
            "face_up": {cid: c.face_up for cid, c in self.cards_by_id.items()},
            "score": self.score, "moves": self.moves
        }

    def restore_snapshot(self, snap):
        self._validate_snapshot(snap)
        self._create_empty_piles()
        for cid, is_up in snap["face_up"].items(): self.cards_by_id[cid].face_up = bool(is_up)
        for cid in snap["stock"]: self.stock.enqueue(self.cards_by_id[cid])
        for cid in snap["waste"]: self.waste.push(self.cards_by_id[cid])
        for i, ids in enumerate(snap["foundations"]):
            for cid in ids: self.foundations[i].push(self.cards_by_id[cid])
        for i, ids in enumerate(snap["tableau"]):
            for cid in ids: self.tableau[i].push(self.cards_by_id[cid])
        self.score, self.moves = int(snap["score"]), int(snap["moves"])
        self._update_tracking()

    def _validate_snapshot(self, snap):
        try:
            if not isinstance(snap, dict): raise ValueError("state is not a dictionary")
            f, t = snap["foundations"], snap["tableau"]
            if len(f) != 4 or len(t) != 7: raise ValueError("invalid foundations or tableau counts")
            all_ids = list(snap["stock"]) + list(snap["waste"]) + [c for sub in f + t for c in sub]
            if len(all_ids) != 52 or set(all_ids) != set(self.cards_by_id): raise ValueError("every card must appear exactly once")
            for i, ids in enumerate(f):
                for pos, cid in enumerate(ids):
                    s, r = Card.parse_id(cid)
                    if s != SUITS[i] or r != pos + 1: raise ValueError("a foundation is out of order")
        except (KeyError, TypeError) as err:
            raise ValueError(f"corrupt game state: {err}") from err

    def _record(self, snapshot):
        self.undo_stack.push(snapshot)
        self.redo_stack.clear()

    def can_undo(self): return not self.undo_stack.is_empty()
    def can_redo(self): return not self.redo_stack.is_empty()

    def undo(self):
        if self.undo_stack.is_empty(): return False, "Nothing to undo."
        self.redo_stack.push(self.make_snapshot())
        self.restore_snapshot(self.undo_stack.pop())
        return True, "Move undone."

    def redo(self):
        if self.redo_stack.is_empty(): return False, "Nothing to redo."
        self.undo_stack.push(self.make_snapshot())
        self.restore_snapshot(self.redo_stack.pop())
        return True, "Move redone."

    def to_dict(self):
        return {
            "version": SAVE_VERSION, "draw_count": self.draw_count,
            "elapsed_seconds": self.elapsed_seconds, "initial_order": list(self.initial_order),
            "state": self.make_snapshot(), "undo_history": self.undo_stack.to_list(),
            "redo_history": self.redo_stack.to_list()
        }

    @classmethod
    def from_dict(cls, data):
        try:
            if not isinstance(data, dict) or data.get("version") != SAVE_VERSION: raise ValueError("unsupported save format")
            game = cls(draw_count=data["draw_count"])
            game.new_game(order=list(data["initial_order"]))
            for snap in list(data["undo_history"]) + list(data["redo_history"]): game._validate_snapshot(snap)
            game.restore_snapshot(data["state"])
            game.elapsed_seconds = data["elapsed_seconds"]
            for snap in data["undo_history"]: game.undo_stack.push(snap)
            for snap in data["redo_history"]: game.redo_stack.push(snap)
            return game
        except (KeyError, TypeError) as err:
            raise ValueError(f"corrupt save data: {err}") from err

    def save_to_file(self, path):
        temp = path + ".tmp"
        with open(temp, "w", encoding="utf-8") as f: json.dump(self.to_dict(), f)
        os.replace(temp, path)

    @classmethod
    def load_from_file(cls, path):
        with open(path, "r", encoding="utf-8") as f: data = json.load(f)
        return cls.from_dict(data)

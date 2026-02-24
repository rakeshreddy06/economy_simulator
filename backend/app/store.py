from __future__ import annotations

from dataclasses import dataclass
from typing import Dict
from uuid import uuid4

from .sim.models import GameState


@dataclass
class InMemoryStore:
    games: Dict[str, GameState]

    def __init__(self) -> None:
        self.games = {}

    def create_game(self, state: GameState) -> str:
        game_id = str(uuid4())
        self.games[game_id] = state
        return game_id

    def get_game(self, game_id: str) -> GameState:
        return self.games[game_id]

    def put_game(self, game_id: str, state: GameState) -> None:
        self.games[game_id] = state


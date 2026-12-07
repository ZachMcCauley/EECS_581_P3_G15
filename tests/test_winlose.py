'''
Author: Jett Viduya, assisted by Claude Opus 5.5 (drafting + syntax), all ideas are provided by human + understood/checked
Purpose: tests for the win/lose screen and how it changes the screen stack
Date: 12/4/26
'''

import pygame
import pytest
from GameManagerManager import GameManagerManager
from GameManagers.GameplayManager import GameplayManager
from GameManagers.WinLoseScreen import WinLoseScreen
from Levels import LEVELS

#builds the stack a finished level would have: [level, win/lose screen]
#(the level screen would sit underneath, but it isn't needed here)
def finish_level(won, level_num=0):
    gmm = GameManagerManager(pygame.display.get_surface(), 60)
    level = LEVELS[level_num]
    gmm.AddGameManager(GameplayManager, level["moves"], dict(level["goal"]), level_num)
    gameplay = gmm.managerStack[-1]
    gameplay.EndLevel(won)
    return gmm, gameplay, gmm.managerStack[-1]

#presses a key on the win/lose screen
def press(screen, key):
    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
    screen.ProcessInputs()

#a win or a loss opens the win/lose screen on top and pauses the level
@pytest.mark.parametrize("won", [True, False])
def test_end_level_opens_screen(won):
    gmm, gameplay, screen = finish_level(won)
    assert isinstance(screen, WinLoseScreen)
    assert screen.won == won
    assert gameplay.surrenderControl
    assert len(gmm.managerStack) == 2

#calling EndLevel twice doesn't stack two screens
def test_end_level_only_once():
    gmm, gameplay, screen = finish_level(True)
    gameplay.EndLevel(True)
    assert len(gmm.managerStack) == 2

#next level only shows up after a win, and not on the last level
def test_next_button_only_when_it_makes_sense():
    assert "NEXT" in finish_level(True, 0)[2].buttons
    assert "NEXT" not in finish_level(False, 0)[2].buttons
    assert "NEXT" not in finish_level(True, len(LEVELS) - 1)[2].buttons

#level select closes this screen and the finished level
def test_level_select_closes_both():
    gmm, gameplay, screen = finish_level(False)
    press(screen, pygame.K_b)
    assert not screen.inGameLoop
    assert screen.removeFromStack == 2

#retry swaps in a fresh copy of the same level with full moves
def test_retry_restarts_same_level():
    gmm, gameplay, screen = finish_level(False, 1)
    gameplay.rem_moves = 0
    press(screen, pygame.K_r)
    newLevel = gmm.managerStack[-2]
    assert newLevel is not gameplay
    assert newLevel.curLevel == 1
    assert newLevel.rem_moves == LEVELS[1]["moves"]
    assert screen.removeFromStack == 1 and not screen.inGameLoop

#next level swaps in the following level
def test_next_starts_following_level():
    gmm, gameplay, screen = finish_level(True, 0)
    press(screen, pygame.K_n)
    assert gmm.managerStack[-2].curLevel == 1
    assert gmm.managerStack[-2].win_con == LEVELS[1]["goal"]

#N does nothing after a loss
def test_next_key_ignored_after_loss():
    gmm, gameplay, screen = finish_level(False, 0)
    press(screen, pygame.K_n)
    assert screen.inGameLoop

#the screen draws without crashing for a win and a loss
@pytest.mark.parametrize("won", [True, False])
def test_render(won):
    finish_level(won)[2].Render()

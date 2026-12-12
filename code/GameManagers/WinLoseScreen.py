'''
Author: Jett Viduya, assisted by Claude Opus 5.5 (drafting + syntax), all ideas are provided by human + understood/checked
Purpose: win/lose screen; shows whether the player beat the level and lets them retry, go to the next level, or go back to level select
Date: 12/4/26

GameplayManager opens this screen on top of itself when a level ends.
The last frame of the level stays in the background, darkened.
Buttons: RETRY (R), NEXT LEVEL (N, only after a win), LEVEL SELECT (B).
'''

import pygame
from GameManagers.SelectionMenu import SelectionMenu
from GameManagers.LevelScreen import MakeTextSprite
from Prefabs.Button import Button
from Levels import LEVELS, DescribeGoal

class WinLoseScreen(SelectionMenu):
    def __init__(self, screen, fps, won, level_num, rem_moves = 0):
        super().__init__(screen, fps)
        self.won = won
        self.levelNum = level_num
        self.remMoves = rem_moves
        self.titleFont = pygame.font.Font(None, 96)
        self.font = pygame.font.Font(None, 48)
        #keep the last frame of the level to draw behind the menu
        self.background = screen.copy()
        #next level only shows up if they won and there is a next level
        self.hasNext = won and level_num is not None and level_num + 1 < len(LEVELS)
        self.buttons["RETRY"] = Button(MakeTextSprite("RETRY", 384, 64, 48), matchWidth=False)
        if self.hasNext:
            self.buttons["NEXT"] = Button(MakeTextSprite("NEXT LEVEL", 384, 64, 48), matchWidth=False)
        self.buttons["SELECT"] = Button(MakeTextSprite("LEVEL SELECT", 384, 64, 48), matchWidth=False)

    #handles clicks on the buttons and the R/N/B shortcuts
    def HandleSingleEvent(self, event: pygame.event.Event) -> None:
        super().HandleSingleEvent(event)
        choice = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            choice = self.hoveredRect
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                choice = "RETRY"
            elif event.key == pygame.K_n and self.hasNext:
                choice = "NEXT"
            elif event.key == pygame.K_b:
                choice = "SELECT"
        match choice:
            case "RETRY":
                self.StartLevel(self.levelNum)
            case "NEXT":
                self.StartLevel(self.levelNum + 1)
            case "SELECT":
                self.BackToLevelSelect()

    #closes this screen and the finished level so the level screen underneath runs again
    def BackToLevelSelect(self):
        if not self.inGameLoop:
            return
        self.inGameLoop = False
        self.removeFromStack = 2

    #swaps the finished level (right under this screen) for a fresh one, then closes this screen
    def StartLevel(self, index):
        if not self.inGameLoop:
            return
        #imported here because GameplayManager also imports this file
        from GameManagers.GameplayManager import GameplayManager
        level = LEVELS[index]
        #copy the goal so playing a level doesn't change the level list
        newLevel = GameplayManager(self.screen, self.fps, level["moves"], dict(level["goal"]), index, level["time"] if "time" in level.keys() else None)
        newLevel.SetOwner(self.owner)
        self.owner.managerStack[-2] = newLevel
        self.inGameLoop = False
        self.removeFromStack = 1

    def Render(self):
        screenDims = self.screen.get_size()
        #darken the last frame of the level so the text is readable
        self.screen.blit(self.background, (0, 0))
        shade = pygame.Surface(screenDims, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 170))
        self.screen.blit(shade, (0, 0))
        #big title: green for a win, red for a loss
        if self.won:
            title = self.titleFont.render("LEVEL COMPLETE!", True, (120, 255, 120))
        else:
            title = self.titleFont.render("OUT OF MOVES", True, (255, 110, 110))
        self.screen.blit(title, title.get_rect(center=(screenDims[0] / 2, screenDims[1] * 0.2)))
        #level name and how it went
        if self.levelNum is not None and 0 <= self.levelNum < len(LEVELS):
            level = LEVELS[self.levelNum]
            if self.won:
                info = f"{level['name']}: cleared with {self.remMoves} moves left"
            else:
                info = f"{level['name']}: needed to clear {DescribeGoal(level['goal'])}"
            text = self.font.render(info, True, (255, 255, 255))
            self.screen.blit(text, text.get_rect(center=(screenDims[0] / 2, screenDims[1] * 0.3)))
        #stack the buttons down the middle
        buttonX = screenDims[0] / 2 - 192
        y = screenDims[1] * 0.42
        for key in ("RETRY", "NEXT", "SELECT"):
            if key in self.buttons:
                self.buttons[key].SetRect(pygame.Rect(buttonX, y, 384, 64))
                y += 112
        for button in self.buttons.values():
            button.Render(self.screen)
        #cursor next to whichever button is hovered
        if self.hoveredRect != "NONE":
            rect = self.buttons[self.hoveredRect].rect
            cursorRect = pygame.Rect(rect.x - 64, rect.centery - 32, 64, 64)
            self.screen.blit(pygame.transform.scale_by(self.resourceManager.cursorSprite, 2), cursorRect)

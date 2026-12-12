#note: EndLevel() and the win/lose screen hookup were added by Jett Viduya, assisted by Claude Opus 5.5 (drafting + syntax), all ideas are provided by human + understood/checked (12/4/26)
import re

import pygame.mouse
#import Grid.TileSwap
#import Grid.TileClear
import Grid.TileActions
from GameManagers.GameManager import GameManager
#from Grid import TileClear
from Grid import TileActions
from Grid.Grid import Grid
from Grid.Vector2Int import Vector2Int
from Grid.Item import Item, PowerUp
from random import randint
from GameManagers.PauseScreen import PauseScreen
# Yes, I know this is bad practice. Do I care? No.
from Grid.TileActions import _findMatch #we are using TileActions now instead of individual files
import os
from re import fullmatch
import random

from ResourceManager import ResourceManager


class GameplayManager(GameManager):
    def __init__(self, screen, fps = 60, moves = 10, win_con = {"piece_mail":4}, level_num = 1, time = None):
        super().__init__(screen, fps)
        # Define our constants first
        # Percentage of the window that the grid occupies for rendering
        self.gridSpace = (0.6, 0.8)
        self.validTileNames = []
        self.draggedTile = None
        self.canSelectTile = True
        self.rem_moves = moves
        self.win_con = win_con
        self.pauseRect = pygame.Rect(8, 8, 64, 64)
        # Also form our grid.
        self.grid = None
        self.FormFromLevelInfo(level_num)
        self.combo = 0
        self.timeSinceLastMove = 0
        self.blinkLambda = lambda : random.gauss(7000, 1000)
        self.blinkTimer = self.blinkLambda()
        self.curLevel = level_num
        self.hasBeenStable = True
        self.timeLeft = None
        if time is not None:
            # 1000 ms grace period
            self.timeLeft = time + 1000
        self.font = pygame.font.Font(None, 128)
        self.lastState = self.StateStr()
    def FormFromLevelInfo(self, level_num=None):
        self.curLevel = level_num
        filename = "./Resources/Levels/level-" + str(level_num) + ".lvl"
        if level_num is None or not os.path.isfile(filename):
            # Also form our grid.
            self.grid = Grid.FormFromDims((8, 8))
            self.validTileNames = self.resourceManager.AllItemNames()
        else:
            file = open(filename, "r")
            # Get positions in grid
            positions = set()
            requiredPositions = set()
            startedPositions = False
            for line in file:
                line = line.strip("\n")
                if startedPositions and not line.startswith("Vector2Int"):
                    break
                elif startedPositions:
                    # We should check our string before running eval in case it somehow contains mallicious code.
                    if not bool(fullmatch("Vector2Int\\(\\d+, *\\d+\\)\\*?", line)):
                        raise RuntimeError("Level line " + line + " is not safe to evaluate, and may be tampered with!")
                    required = False
                    if line.endswith("*"):
                        required = True
                        line = line.rstrip("*")
                    pos = eval(line)
                    positions.add(pos)
                    if required:
                        requiredPositions.add(pos)
                elif line.startswith("Positions:"):
                    startedPositions = True
                    continue
                else:
                    continue
            self.grid = Grid(positions)
            # Mark required positions
            for pos in requiredPositions:
                self.grid.GetTileByPosition(pos).needsToBeCleared = True
            # Determine which items are in play.
            startedItems = False
            file.seek(0)
            for line in file:
                line = line.strip("\n")
                if startedItems and line.endswith(":"):
                    break
                elif startedItems:
                    self.validTileNames.append(line)
                elif line.startswith("Items:"):
                    startedItems = True
                    continue
                else:
                    continue
            file.close()
        for space in self.grid.AllPositions():
            self.GenerateItemForTile(space, False)
        self.ChangeTilesToAvoidMatches()
    def RunInternal(self): #return 0 if game is still running, 1 if game is won, 2 if game is lost
        won = self.HasWon()
        hasMatches = len(_findMatch(self.grid, 3)) > 0
        if won and self.grid.IsStable() and not hasMatches:
            print("Game Won")
            self.resourceManager.UpdateData(self.curLevel) #update level completion data file
            self.EndLevel(True)
            return
        if (self.rem_moves <= 0 or (self.timeLeft is not None and self.timeLeft < 0)) and self.grid.IsStable() and not hasMatches:
            print("Game Lost")
            self.EndLevel(False)
            return
        # Update board state string
        willBeStable = not hasMatches and self.grid.IsStable()
        if not self.hasBeenStable and willBeStable:
            self.lastState = self.StateStr()
        self.hasBeenStable = willBeStable
        if pygame.mouse.get_pressed()[0]:
            selectingTile = self.grid.GetMousePositionInGrid()
            if self.draggedTile is not None and selectingTile is not None and self.draggedTile != selectingTile:
                t1 = self.grid.GetTileByPosition(self.draggedTile)
                t2 = self.grid.GetTileByPosition(selectingTile)
                swapped = TileActions.callTileSwap(t1, t2)
                if swapped:  # makes sure the tiles can be swapped for powerup activation.
                    activated = TileActions.activatePowerupsOnSwap(self.grid, self.win_con, self.draggedTile, selectingTile)
                    if not activated and TileActions.clearMatch(self.grid, self.win_con, powerupPos=selectingTile) == 0: #no matches or powerups
                        TileActions.callTileSwap(t1, t2) #revert to previous state
                    else:
                        self.draggedTile = None
                        self.canSelectTile = False
                        self.rem_moves -= 1
                        self.timeSinceLastMove = 0
            elif self.canSelectTile and self.hasBeenStable:
                self.draggedTile = selectingTile
        else:
            self.draggedTile = None
        super().RunInternal()
        # And render our grid
        self.combo += TileActions.clearMatch(self.grid, self.win_con)
        if self.grid.IsStable():
            self.combo = 0
            self.timeSinceLastMove += self.timeSinceLastTick
            self.blinkTimer -= self.timeSinceLastTick
        if self.blinkTimer < -200:
            self.blinkTimer = self.blinkLambda()
        # Update time left
        if self.timeLeft is not None:
            self.timeLeft -= self.timeSinceLastTick
        self.CheckAllTilesItems()
        self.Render()
        return
    # Generate an item for a tile.
    def GetItemForTile(self, tilePosition):
        # Down is up. Don't think about it too hard.
        if self.grid.ContainsPosition(tilePosition + Vector2Int.Down()):
            # Tile is not at top of grid. Pull from above.
            aboveTile = self.grid.GetTileByPosition(tilePosition + Vector2Int.Down())
            self.grid.GetTileByPosition(tilePosition).item = aboveTile.StealItemFromMe()
        else:
            self.GenerateItemForTile(tilePosition, True)
    def GenerateItemForTile(self, tilePosition, doFall):
        # Tile is at top of grid. Generate a new item.
        spriteName = self.validTileNames[randint(0, len(self.validTileNames) - 1)]
        sprite = self.resourceManager.GetItem(spriteName)
        item = Item(spriteName, sprite, 1 if doFall else 0)
        self.grid.GetTileByPosition(tilePosition).item = item
    def CheckAllTilesItems(self):
        for pos in self.grid.AllPositions():
            tile = self.grid.GetTileByPosition(pos)
            if tile.item is None:
                self.GetItemForTile(tile.position)
    def HandleSingleEvent(self, event: pygame.event.Event) -> None:
        super().HandleSingleEvent(event)
        mousePos = pygame.mouse.get_pos()
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.pauseRect.collidepoint(mousePos):
            self.DoPause()
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.canSelectTile = True
        elif event.type == pygame.KEYDOWN and event.key in {pygame.K_p, pygame.K_b}:
            self.DoPause()
    def SetRequirements(self, moves, win_con):
        self.rem_moves = moves
        self.win_con = win_con
    def Render(self):
        # Render Catland
        catName = "catLand"
        if self.combo >= 4:
            catName = "catLandBazingaWaow"
        elif self.combo >= 2:
            catName = "catLandBazinga"
        elif self.rem_moves <= 0 or (self.timeLeft is not None and self.timeLeft < 5000):
            catName = "catLandEvil"
        elif self.HasWon():
            catName = "catLandGood"
        elif self.blinkTimer < 0 and self.timeSinceLastMove > 10000:
            catName = "catLandBlink"
        catSprite = self.resourceManager.GetCat(catName)
        catSprite = pygame.transform.scale_by(catSprite, (self.screen.get_size()[0] / catSprite.get_width()))
        self.screen.blit(catSprite, (0, (self.screen.get_size()[1] - catSprite.get_height()) / 2))
        # Render goals
        offset = 96
        for goal in self.win_con.keys():
            if self.win_con[goal] != 0:
                itemSprite = self.resourceManager.GetItem(goal)
                itemSprite = pygame.transform.scale_by(itemSprite, (96 / itemSprite.get_width()))
                positionRect = pygame.rect.Rect(self.screen.get_width() - 112 , self.screen.get_height() - 16 - offset, 96, 96)
                textRect = pygame.rect.Rect(self.screen.get_width() - 240, self.screen.get_height() - 16 - offset, 96, 96)
                self.screen.blit(itemSprite, positionRect)
                # Print the number of items to clear
                renderText = self.font.render(str(self.win_con[goal]), True, (255, 255, 255))
                self.screen.blit(renderText, textRect)
                offset += 96
        # End render goals
        # Render time limit
        if self.timeLeft is not None:
            timerText = f"{self.timeLeft // 60000}:{((self.timeLeft // 1000) % 60):02}"
            textRect = pygame.rect.Rect(self.screen.get_width() - 16 - len(timerText) * 44, self.screen.get_height() - 16 - offset, 112, 96)
            timer = self.font.render(timerText, True, (255, 255, 255))
            self.screen.blit(timer, textRect)
        # End render time limit
        pauseSprite = pygame.transform.scale_by(self.resourceManager.pauseButton, 2)
        self.screen.blit(pauseSprite, self.pauseRect)
        self.grid.Render(self.screen, self.gridSpace, self.timeSinceLastTick)
    #opens the win/lose screen on top of the level; that screen decides what happens next
    def EndLevel(self, won):
        if self.surrenderControl:
            return
        #imported here because WinLoseScreen also imports this file
        from GameManagers.WinLoseScreen import WinLoseScreen
        try:
            os.remove("./Resources/GameData/levelprogress.data")
        except FileNotFoundError:
            pass
        self.surrenderControl = True
        self.owner.AddGameManager(WinLoseScreen, won, self.curLevel, self.rem_moves)
    def DoPause(self):
        if not self.surrenderControl and self.inGameLoop:
            # Pausing reduces timer by 5 sec
            if self.timeLeft is not None:
                self.timeLeft -= 5000
            # Pause the game
            self.surrenderControl = True
            self.owner.AddGameManager(PauseScreen)
            print("Pause")
    """
        Reassign the items in tiles to avoid any matches.
        Call this when the grid is initially formed
        This is not the most efficient implementation of
        This function, and it's worst case time complexity
        Is O(Infinity), but I don't care.
    """
    def ChangeTilesToAvoidMatches(self):
        matches = _findMatch(self.grid)
        while len(matches) > 0:
            firstMatch = matches[0]
            pos = firstMatch["positions"][0]
            self.GenerateItemForTile(pos, False)
            matches = _findMatch(self.grid)
    def HasWon(self):
        # Check special win condition
        for pos in self.grid.AllPositions():
            tile = self.grid.GetTileByPosition(pos)
            if tile.needsToBeCleared:
                return False
        won = True
        for value in self.win_con.values():
            if value != 0:
                won = False
        return won
    # Returns the state of the game
    def StateStr(self) -> str:
        toReturn = f"Level Number:\n{self.curLevel}\n"
        toReturn += "Spaces:\n"
        for space in self.grid.AllPositions():
            toReturn += f"{repr(space)}\t{self.grid.GetTileByPosition(space)}\n"
        toReturn += f"Requirements:\n{repr(self.win_con)}\n"
        toReturn += f"Moves Left:\n{self.rem_moves}\n"
        return toReturn
    def __str__(self) -> str:
        return self.lastState + f"Time Left:\n{self.timeLeft}"
    def OnSurrenderControl(self):
        if not (self.HasWon() or self.rem_moves <= 0):
            level = open("./Resources/GameData/levelprogress.data", "w")
            level.write(str(self))
            level.close()
    @staticmethod
    def ParseFromSaved(screen, fps = 60):
        levelState = open("./Resources/GameData/levelprogress.data", "r")
        state = -1
        toReturn = None
        for line in levelState:
            line = line.strip()
            if len(line) == 0:
                continue
            if line in ["Level Number:", "Spaces:", "Requirements:", "Moves Left:", "Time Left:"]:
                state = state+1
                continue
            match state:
                case 0:
                    # Level number
                    lNum = int(line)
                    toReturn = GameplayManager(screen, fps, None, None, lNum)
                case 1:
                    # Items
                    data = line.split("\t")
                    needsClear = data[1].startswith("*")
                    data[1] = data[1].strip("*")
                    if not bool(fullmatch("Vector2Int\\(\\d+, *\\d+\\)", data[0])):
                        raise RuntimeError("Level line " + data[0] + " is not safe to evaluate, and may be tampered with!")
                    pos = eval(data[0])
                    spriteName = data[1]
                    # Check for powerup
                    powerType = None
                    if re.fullmatch(".*->.*", spriteName):
                        powerType = spriteName.split("->")[1]
                        powerType = powerType.strip()
                        spriteName = spriteName.split("->")[0]
                        spriteName = spriteName.strip()
                    sprite = ResourceManager.Instance.GetItem(spriteName)
                    item = None
                    if powerType is None:
                        item = Item(spriteName, sprite, 0)
                    else:
                        item = PowerUp(spriteName, powerType, sprite)
                    tile = toReturn.grid.GetTileByPosition(pos)
                    tile.item = item
                    tile.needsToBeCleared = needsClear
                case 2:
                    toReturn.win_con = eval(line)
                case 3:
                    toReturn.rem_moves = int(line)
                case 4:
                    try:
                        toReturn.timeLeft = int(line)
                    except ValueError:
                        toReturn.timeLeft = None
        levelState.close()
        toReturn.lastState = toReturn.StateStr()
        return toReturn
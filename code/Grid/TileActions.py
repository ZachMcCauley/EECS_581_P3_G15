#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Nov  8 15:32:27 2026

authors: em, emilia davis, 
checked work and compatability with deepseek AI and chatGPT 
"""
'''
Powerup Execution + Match Finding by Emilia Davis
Assisted by Claude Sonnet 5.5.
Ideas provided by a human.
All generated code understood and checked.
'''

from Grid.Vector2Int import Vector2Int
from Grid.Item import Item, PowerUp
from ResourceManager import ResourceManager
import pygame

def SelectedTile():  #insertParams
    #fill in user input
    #return True if selected 
    return True 

def callTileSwap(Tile1, Tile2): #check if swap is valid 
    if Tile1.IsAdjacentTo(Tile2):
        TileSwap(Tile1, Tile2)
        return True
    else: #play incorrect annimation 
        #animation call here
        return False 

def TileSwap(Tile1, Tile2):
    Tile1.item, Tile2.item = Tile2.item, Tile1.item
    return True


d = (Vector2Int.Right(), Vector2Int.Up())
def _findMatch(grid, minLen = 3):
    candidates = []
    shapes = [("T", TSHAPE), ("L", LSHAPE)]

    #searches for T and L shapes in all orientations
    for pos in grid.AllPositions():
        for shapeName, shape in shapes:
            for orientation in getAllOrientations(shape):  #orientation check starts
                if not matchedShape(grid, pos, orientation):
                    continue

                positions = [
                    pos + Vector2Int(x, y)
                    for x, y in orientation
                ]
                intersectionOffset = findIntersection(orientation)
                intersection = (
                    pos + Vector2Int(*intersectionOffset)
                    if intersectionOffset is not None
                    else None
                )
                candidates.append({
                    "type": shapeName,
                    "positions": positions,
                    "intersection": intersection,
                })

    #collect maximal horizontal and vertical runs for line matches
    for direction in d:
        for pos in grid.AllPositions():
            tile = grid.GetTileByPosition(pos)
            if tile.item is None:
                continue

            previousPos = pos - direction
            if grid.ContainsPosition(previousPos):
                previousTile = grid.GetTileByPosition(previousPos)
                if previousTile.item is not None and previousTile.item == tile.item:
                    continue

            run = [pos]
            nextPos = pos + direction
            while grid.ContainsPosition(nextPos):
                nextTile = grid.GetTileByPosition(nextPos)
                if nextTile.item is None or nextTile.item != tile.item:
                    break
                run.append(nextPos)
                nextPos += direction

            if len(run) >= minLen:
                if len(run) >= 5:
                    matchType = "LINE5"
                elif len(run) == 4:
                    matchType = "LINE4"
                else:
                    matchType = "LINE3"

                candidates.append({
                    "type": matchType,
                    "positions": run,
                })

    #lower values indicate higher priority
    priority = {"T": 1, "L": 1, "LINE5": 0, "LINE4": 2, "LINE3": 3} 
    candidates.sort(
        key=lambda match: (
            priority[match["type"]],
            -len(match["positions"]),
        )
    )

    selected = []
    occupied = set()
    for match in candidates:
        positions = set(match["positions"])
        if positions & occupied:
            continue
        selected.append(match)  
        occupied.update(positions)

    return selected


def _clearTile(grid, win_con, pos):
    tile = grid.GetTileByPosition(pos)
    if tile.item is not None: # ignore if empty tile
        tile.item.OnClear(pos)
        if tile.item.name in win_con and win_con[tile.item.name] > 0: # dec win con score if valid item
            win_con[tile.item.name] -= 1
    tile.item = None # remove item


def clearMatch(grid, win_con, minLen = 3, powerupPos=None) -> int: #get rid of tiles that are matched from grid 
    #do not match tiles while grid is unstable
    if not grid.IsStable():
        return 0
    matched = _findMatch(grid, minLen)
    for pattern in matched:
        matchType = pattern["type"]
        positions = pattern["positions"]

        #pick the tile that survives and becomes a powerup
        preservedPos = pattern.get("intersection")  # T and L (None for LINE3)
        if matchType in ("LINE4", "LINE5"):
            if powerupPos is not None and powerupPos in positions:
                preservedPos = powerupPos
            else:
                preservedPos = positions[len(positions) // 2]  # fallback for cascades / other swapped tile

        for pos in positions:
            if preservedPos is not None and pos == preservedPos:  # None guard fixes the crash
                continue
            _clearTile(grid, win_con, pos)

        if preservedPos is not None:
            tile = grid.GetTileByPosition(preservedPos)
            if tile.item is not None:
                spriteName = None
                match matchType:
                    case "LINE4" | "LINE5":
                        spriteName = "claw"
                    case _:
                        spriteName = "rainbow_powerup"
                baseName = tile.item.name  # grab the name before wrapping it
                tile.item = PowerUp(
                    spriteName,
                    powerup_type=matchType,
                    sprite=ResourceManager.Instance.GetItem(spriteName).convert_alpha(),
                )
                print(f"Powerup spawned: {tile.item.powerup_type} ({baseName}) at {preservedPos}")

    return len(matched)


def _powerupTargets(grid, pos, powerupType, partnerName):  # track what tiles are targeted by a specific powerup so they can be easily cleared
    targets = []
    if powerupType == "LINE4": # all in same row
        targets = [p for p in grid.AllPositions() if p.y == pos.y]
    elif powerupType == "LINE5": # all matching the swapped item
        targets = [p for p in grid.AllPositions()
                   if grid.GetTileByPosition(p).item is not None
                   and grid.GetTileByPosition(p).item.name == partnerName]
    else: # 3x3 area for L/T piece
        targets = [p for p in grid.AllPositions()
                   if abs(p.x - pos.x) <= 1 and abs(p.y - pos.y) <= 1]
    return targets

def activatePowerup(grid, win_con, pos, partnerPos):
    queue = [pos] # queue incase there are multiple powerups that trigger
    done = set() # list of tiles already handled (removed)
    while queue:
        current = queue.pop()
        if current in done or not grid.ContainsPosition(current):
            continue
        item = grid.GetTileByPosition(current).item
        if item is None:
            continue
        done.add(current)
        if not isinstance(item, PowerUp):
            _clearTile(grid, win_con, current)
            continue

        partnerItem = grid.GetTileByPosition(partnerPos).item if partnerPos is not None else None # 5long will remove all colors of its partners type 
        partnerName = partnerItem.name if partnerItem is not None else item.name # but will fallback on own color if there is no partner for any reason

        targets = _powerupTargets(grid, current, item.powerup_type, partnerName)
        if partnerPos is not None:
            targets.append(partnerPos) # swapped tile
        targets.append(current) # current tile (powerup)
        for t in targets:
            if t in done and t != current: # skip handled
                continue
            other = grid.GetTileByPosition(t).item
            if other is None:
                continue
            if isinstance(other, PowerUp) and t != current:
                queue.append(t) # to handle chains going off
            else:
                _clearTile(grid, win_con, t)
        partnerPos = None

def activatePowerupsOnSwap(grid, win_con, pos1, pos2) -> bool: 
    activated = False
    for a, b in ((pos1, pos2), (pos2, pos1)):
        item = grid.GetTileByPosition(a).item
        if isinstance(item, PowerUp): # check for powerup
            activatePowerup(grid, win_con, a, b) # activate if is powerup
            activated = True
    return activated

#swap tiles at given positions, returns False if any error, True upon success
#swap is done by changing the values of dctionary and then updating posiiton in GridTile to match its key 
def SwapTiles(grid, pos1: Vector2Int, pos2: Vector2Int) -> bool: #similar to ContainsPosition, accessing position in grid 
    #what about swapping two empty tiles? 
    #check that both positions are in grid 
    if (grid.ContainsPosition(pos1) and grid.ContainsPosition(pos2)): 
        Tile1=grid.grid[pos1] 
        Tile2=grid.grid[pos2]
        if not Tile1.IsAdjacentTo(Tile2): 
            print ("tiles not adjacent")
            return False 
        grid.grid[pos1], grid.grid[pos2] = Tile2, Tile1 #swap the tiles positions in grid dictionary  
        Tile1.position, Tile2.position = pos2, pos1 #update positions to match the dictionary keys 
        return True #if it made it this far it deserves to return true 
    else: 
        print("one of the tiles is not in grid")
        return False 
        
#shapes in grid for T, L, and xxxx, xxxxx matches 
#this is just tempate for shape, make into Vector2Int l8r and use algo for checking if shape exists from positions on grid 
#use algebra/multipliers 
TSHAPE= [(0, 0), (1, 0), (2, 0), (1, 1)]
LSHAPE= [(0, 0), (0, 1), (0, 2), (1, 0)]
LINE3= [(0, 0), (1, 0), (2, 0)]
LINE4= [(0, 0), (1, 0), (2, 0),(3, 0)]
LINE5= [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0)]

#want L and T shape to be recognized even when flipped REVISIT 
def rotateShape(shape): #assisted w AI 
    rotated=[]
    for x, y in shape:
        rotated.append((-y, x))
    return rotated

def flipShape(shape): #assisted w AI 
    flipped=[]
    for x, y in shape:
        flipped.append((-x, y))
    return flipped

def fixShape(shape): #other functions make coords neg, so we need to make them pos again 
    minX=min(x for x, y in shape)
    minY=min(y for x, y in shape)
    normalized=[]
    for x, y in shape:
        normalized.append((x-minX, y-minY))
    return tuple(sorted(normalized))

def getAllOrientations(shape): 
    orientations=[]
    current=shape

    for i in range(4): #rotate 4 times 
        normal=fixShape(current) #normal orientation 
        if normal not in orientations: 
            orientations.append(normal) #only append new stuff 
        
        flipped=fixShape(flipShape(current)) #reflected orientation
        if flipped not in orientations: 
            orientations.append(flipped)
        current=rotateShape(current) #rotate before next iteration 
    return orientations #all possible orientations 

def findIntersection(shape): #finds intersection of T and L shapes
    shapeSet = set(shape)

    for x, y in shape:
        hasHorizontalNeighbor = (
            (x - 1, y) in shapeSet or (x + 1, y) in shapeSet
        )
        hasVerticalNeighbor = (
            (x, y - 1) in shapeSet or (x, y + 1) in shapeSet
        )

        if hasHorizontalNeighbor and hasVerticalNeighbor:
            return (x, y)

    return None

def matchedShape(grid, startPos, shape): #check that a given shape has all the same tiles otherwise its not a match 
    firstPos = startPos + Vector2Int(*shape[0])
    if not grid.ContainsPosition(firstPos):
        return False

    firstTile = grid.GetTileByPosition(firstPos)
    if firstTile.item is None:
        return False

    for x, y in shape:
        checkPos = startPos + Vector2Int(x, y)
        if not grid.ContainsPosition(checkPos):
            return False

        checkTile = grid.GetTileByPosition(checkPos)
        if checkTile.item is None or checkTile.item != firstTile.item:
            return False

    return True
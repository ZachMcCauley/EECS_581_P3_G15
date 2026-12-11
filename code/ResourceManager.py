import os
import pygame

class ResourceManager:
    def __init__(self, path = "./Resources/Items"):
        self.resources = dict()
        ResourceManager.Instance = self
        for filename in os.listdir(path):
            noAffix = filename.split('.')[0]
            self.resources[noAffix] = pygame.image.load(f"{path}/{filename}").convert_alpha()
        self.catLand = dict()
        for filename in os.listdir("./Resources/CatLand"):
            noAffix = filename.split('.')[0]
            self.catLand[noAffix] = pygame.image.load(f"./Resources/CatLand/{filename}").convert_alpha()
        self.cursorSprite = pygame.image.load("./Resources/Menu/Selector.png").convert_alpha()
        self.menuSprites = dict()
        self.menuSprites["PLAY"] = pygame.image.load("./Resources/Menu/PlayButton.png").convert_alpha()
        self.menuSprites["CONTINUE"] = pygame.image.load("./Resources/Menu/ContinueButton.png").convert_alpha()
        self.menuSprites["QUIT"] = pygame.image.load("./Resources/Menu/QuitButton.png").convert_alpha()
        self.menuSprites["TITLE"] = pygame.image.load("./Resources/Menu/Title.png").convert_alpha()
        self.pauseButton = pygame.image.load("./Resources/Menu/pause.png").convert_alpha()
    def AllItemNames(self) -> list:
        return list(self.resources.keys())
    def GetItem(self, name) -> pygame.sprite.Sprite:
        return self.resources[name]
    def GetMenuSprite(self, name):
        return self.menuSprites[name]
    def GetMenuCursor(self):
        return self.cursorSprite
    def GetCat(self, name = "catLand"):
        return self.catLand[name]
    def UpdateData(self, level_num = None, score = 0):
        gameData = {}
        try:
            with open("./Resources/GameData/gameprogress.data") as f:
                for line in f:
                    line = line.split()
                    gameData[int(line[0])] = int(line[1])
            if level_num is not None and score > gameData[level_num]:
                gameData[level_num] = score
        except:
            if level_num is not None:
                gameData[level_num] = score
        with open("./Resources/GameData/gameprogress.data", "w+") as f:
            for key, value in gameData.items():
                f.write(str(key) + " " + str(value) + "\n")
    Instance = None
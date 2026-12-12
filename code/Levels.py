'''
Author: Jett Viduya, Claude
Purpose: list of levels the player can pick on the level screen
Date: 11/11/26

Each level has a name, how many moves the player gets, and the goal:
how many of each piece they need to clear to win.
To add a level, add another entry to LEVELS.

Note by Ryan: You must also add a corresponding level in Resources/Levels.
'''

ROW_WIDTH = 5

LEVELS = [
    #level 1 matches the original default (10 moves, 4 mail pieces)
    {"name": "Level 1", "moves": 10, "goal": {"piece_mail": 3, "piece_recycle bin": 3}},
    {"name": "Level 2", "moves": 12, "goal": {"piece_folder": 8}},
    {"name": "Level 3", "moves": 15, "goal": {"piece_chat": 6, "piece_clock": 6, "piece_save": 6}},
    {"name": "Level 4", "moves": 15, "goal": {"piece_save": 12}},
    {"name": "Level 5", "moves": 20, "goal": {"piece_chat": 7, "piece_clock": 7, "piece_save": 6, "piece_notepad": 6}},
    {"name": "Full House", "moves": 12, "goal": {}, "description" : "Clear tiles in all required spaces."},
    {"name": "Line Piece", "moves": 13, "goal": {}, "description" : "Clear tiles in all required spaces."},
    {"name": "Inaccessible", "moves": 12, "goal" : {}, "description" : "Clear tiles in all required spaces."},
    {"name": "Time Attack", "moves": 15, "goal" : {"piece_clock": 24}, "time" : 60000},
    {"name": "All At Once", "moves": 30, "goal" : {"piece_clock": 9, "piece_mail" : 9, "piece_notepad" : 9, "piece_stickynote" : 9, "piece_folder" : 9, "piece_recycle bin" : 9, "piece_chat" : 9}, "time" : 105000}
]

def DescribeGoalSpecial(level):
    if "description" in level.keys():
        return level["description"]
    else:
        time = ""
        if "time" in level.keys():
            time = f" in {level["time"] // 60000}:{((level["time"] // 1000) % 60):02}"
        return "clear " + DescribeGoal(level["goal"]) + time

#turns a goal like {"piece_mail": 4} into "4 mail" for showing on screen
def DescribeGoal(goal):
    return ", ".join(f"{count} {name.replace('piece_', '')}" for name, count in goal.items())

from time import time as t
from cli import c

class ProgressBar():
    def __init__(self):
        self.l_part = []
        self.l_bars = [" ", "▏", "▎", "▍", "▌", "▋", "▊", "▉", "█"]

    def Update(self, num = None):
        #d_temp = self.l_part[-1]
        d_temp = self.l_part[-1]
        if num != None:
            d_temp["nowNum"] = num
        else:
            d_temp["nowNum"] += 1
        MaxBars = 20
        Str = ""
        for i in self.l_part[1:]:
            maxBars = 2
            d_temp = i
            currentProgress = d_temp["nowNum"]/d_temp["totalNum"]
            #最多n个完整方块，共8*n个分块
            totalBars = int(currentProgress*8*maxBars)
            full = totalBars // 8
            half = totalBars % 8
            #win10的修正(因为一个全方块的大小是两个最大方块)
            #bars = full*self.l_bars[-1] + self.l_bars[half]
            bars = full*self.l_bars[-1]*2 + self.l_bars[half]
            emptys = "  "*(maxBars-full-1)
            if currentProgress > 1:
                currentProgress = 1
            Str += d_temp["text"] + " |" + bars + emptys + "| %.2f%%" % (currentProgress*100)
            MaxBars -= (len(d_temp["text"])*2 + 4 + len(emptys) + len(bars)*2 + 6)//2
        d_temp = self.l_part[0]
        currentProgress = d_temp["nowNum"]/d_temp["totalNum"]
        #最多n个完整方块，共8*n个分块
        totalBars = int(currentProgress*8*MaxBars)
        full = totalBars // 8
        half = totalBars % 8
        #win10的修正(因为一个全方块的大小是两个最大方块)
        #bars = full*self.l_bars[-1] + self.l_bars[half]
        bars = full*self.l_bars[-1]*2 + self.l_bars[half]
        emptys = "  "*(MaxBars-(full+1))
        if currentProgress > 1:
            currentProgress = 1
        tStr = d_temp["text"] + " |" + bars + emptys + "| %.2f %% " % (currentProgress*100) + Str
        c.Say(text = tStr, end = "", cleanUp = True)
        d_temp["lastLength"] = len(tStr)
        #sys.exit(0)

    def AddPart(self, text, totalNum):
        d_temp = {
        "text":text,
        "totalNum":totalNum,
        "nowNum":0
        }
        self.l_part.append(d_temp)

    def PopPart(self):
        self.l_part.pop(-1)

progressBar = ProgressBar()
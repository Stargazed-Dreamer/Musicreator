import ctypes
import numpy as np

lg2 = np.log(2)

class Global():
    def __init__(self):
        self.indentationCount = 0
        self.d_temp = ""
        #
        self.usePreFile = False
        self.savePreFile = False
        self.saveMemoryMode = 0
        self.memoryRestriction = 1024
        #b{}<>@#^!~mfp[:]0123456789/*-+_&$()%
        self.l_banReplace = list("<>@$:")
        self.l_LowercaseLetters = list("qwertyuioasdghjklzxcvbn")
        self.l_numbers = list("0123456789")
        self.l_pitchStart = list("ABCDEFGP(%")
        self.l_belongToRhymth = list("0123456789+-*/.")
        self.l_lineControlCharacter = list("&}")
        self.l_controlCharacter = list("^!&")
        self.l_stressSymbol = list("mfp")
        self.l_stress = ["ppp", "pp", "p", "mp", "m", "mf", "f", "ff", "fff"]
        self.l_longControlCharacter = list("><@")
        self.l_funcNames = []
        self.l_chordNotes = []
        self.l_backAppoggiatura = []
        self.d_pitchCharacter = {
        "#":1,
        "b":-1,
        "+":12,
        "-":-12,
        }
        self.d_pitchTable = {
                             "C":0,
                             "D":2,
                             "E":4,
                             "F":5,
                             "G":7,
                             "A":9,
                             "B":11,
                             "P":-999,
                             }
        self.d_reversePitchTable = {
                             0:"C",
                             1:"C#",
                             2:"D",
                             3:"D#",
                             4:"E",
                             5:"F",
                             6:"F#",
                             7:"G",
                             8:"G#",
                             9:"A",
                             10:"A#",
                             11:"B",
                             }

    def HalfInit(self):
        #全局可变参数
        self.d_state = {
                        "}":False,
                        "&":False,
                        "<":False,
                        ">":False,
                        "@":False,
                        "toneColour":False,
                       }
        self.d_stressTable = {
                "ppp":0.3,
                "pp":0.5,
                "p":0.8,
                "mp":0.9,
                "m":1,
                "mf":1.2,
                "f":1.5,
                "ff":1.8,
                "fff":2.2,
                "<":[0.3, 1.5, 2],
                ">":[1.5, 0.3, 2],
        }
        self.d_basicData = {
                        "speed":120,
                        "toneColour":"piano",
                        "stress":1,
                        "defalteRhyme":4,
                        "replace":{},
                        }
        self.d_controlCharacter = {
                        "all":[],
                        "C":[],
                        "D":[],
                        "E":[],
                        "F":[],
                        "G":[],
                        "A":[],
                        "B":[],
                        "P":[],
                        }

    def GetSHA256(self, file):
        import hashlib
        m = hashlib.sha256()   #创建hash对象
        with open(file,'rb') as f:
            data = f.read(4096)
            while data:
                #更新hash对象
                m.update(data)
                data = f.read(4096)
        #返回hash对象
        return m.hexdigest()    

    def Warning(self, text, line):
        if isinstance(line, int):
            self.UniversalPrint(self.indentationCount*"    " + "Warning (line " + str(line) + "): " + text, mode = "Warning")
        else:
            self.UniversalPrint(self.indentationCount*"    " + "Warning (" + str(line) + "): " + text, mode = "Warning")
        self.UniversalPrint()

    def UniversalPrint(self, text = "", end = "\n", target = -11, fg = 7, bg = 0, mode = "defalte", restore = True):
        '''
        targrt可选值：-10 -11 -12
        分别代表控制 标准输入 标准输出 标准错误

        fg、bg是前景、背景色，可选择0~15，是CMD的标准色，具体可在CMD中使用“color /?”来查看
        可以为以下任何值:

        0 = 黑色       8 = 灰色
        1 = 蓝色       9 = 淡蓝色
        2 = 绿色       10 = 淡绿色
        3 = 浅绿色     11 = 淡浅绿色
        4 = 红色       12 = 淡红色
        5 = 紫色       13 = 淡紫色
        6 = 黄色       14 = 淡黄色
        7 = 白色       15 = 亮白色

        mode可选值：Waring Error
        对应预设颜色 黄 红
        若mode不是以上任何一个值，将使用fg和bg
        

        restore 是否恢复None模式
        '''
        if mode == "defalte":
            print(text, end = end)
            return
        elif mode == "Warning":
            color = 6
        elif mode == "Error":
            color = 4
        else:
            color =  bg + fg
        handle = ctypes.windll.kernel32.GetStdHandle(target)
        ctypes.windll.kernel32.SetConsoleTextAttribute(handle, color)
        print(text, end = end)
        if restore:
            ctypes.windll.kernel32.SetConsoleTextAttribute(ctypes.windll.kernel32.GetStdHandle(target), 7)

g = Global()
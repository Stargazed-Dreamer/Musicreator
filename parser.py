import numpy as np
from global_state import g
from note import MusicalNote
from config import d_toneColour

class ParseInput():
    def __init__(self):
        self.tiesTime = 0.05
        self.warningMaxSpeed = 240
        self.warningMaxStress = 3
        self.warningMinStress = 0.1
        self.warningMaxDefalteRhyme = 16
        self.maxAppoggiaturaCount = 3
        self.defaultAppoggiaturaSpeed = 32
        self.defaultAppoggiaturaRelativeStress = 0.9
        self.RelativeStrengthOfStress = 1.2
        self.DefaultStaccatoDuration = 0.2

    def GetCharacter(self):
        if self.l_transferedCharacter != []:
            return self.l_transferedCharacter[0]
        s_src = self.s_musicScore[0]
        if (s_src not in self.d_replace) or (self.b_stopReplace):
            return s_src
        self.l_transferedCharacter = [i for i in list(self.d_replace[s_src])]
        return self.l_transferedCharacter[0]

    def PopCharacter(self, num = 1):#用于去除前num个字符并为报错保存当前行的所有字符
        if self.l_transferedCharacter != [] and self.l_transferedCharacter.pop(0) == "$":
            if self.b_stopReplace:
                self.b_stopReplace = False
            else:
                self.b_stopReplace = True
        if self.l_transferedCharacter == []:
            self.s_currentPopedCharacters += self.s_musicScore[:num]
            self.s_musicScore = self.s_musicScore[num:]

    def SortingFunction_1(self, inputNote):#以结尾计时的计算中的对节奏进行排序的key Function
        return inputNote.time

    def Split_noLoss(self, s, s_separator):
        l_separator = list(s_separator)
        l_output = []
        nowstr = ""
        while s != "":
            if s[0] in l_separator:
                l_output.append(nowstr)
                l_output.append(s[0])
                nowstr = ""
            else:
                nowstr += s[0]
            s = s[1:]
        l_output.append(nowstr)
        num = 0
        for i in range(len(l_output)):
            if l_output[i+num] == "":
                l_output.pop(i+num)
                num -= 1
        return l_output

    def HandleOriginalMusicScore(self, originalMusicScore):#主要函数
        #字符串乐谱主体
        self.s_musicScore = originalMusicScore
        #替换字典
        self.d_replace = {}
        #待处理字符列表
        self.l_transferedCharacter = []
        self.b_stopReplace = False
        #每一个音符列表前的时间标识，用于校正播放
        nowTime = 0
        #最终输出
        l_outputMusicScore = []
        #以下是关键逻辑区
        #用于报错
        lineCount = 1
        #在全文结尾处保证有一个换行
        if self.s_musicScore[-1] != "\n":
            self.s_musicScore = self.s_musicScore + "\n"
        #无用字符替换
        l_uselessCharacter = list(" -=\t")
        #初始化
        g.HalfInit()
        #总乐谱由一个一个的列表（l_nowData）组成，其中每个列表都是【时间标识，【音符1，音符2，……】】的形式
        l_nowData = []
        #这个就是所谓的，【音符1，音符2，……】
        l_nowNoteData = []
        #防止空行（指各类没有音符的注释、记号 行）
        b_lineNotEmpty = False
        self.nowNote = None
        #储存当前行删除的字符，用于报错
        self.s_currentPopedCharacters = ""
        #当前行最长的节奏，用于对应时间标识
        longestTime = 0
        #用于无设置时继承上一个设置
        lastNote = None
        #符号池
        l_nowSymbolPool = []
        try:
            while self.s_musicScore != "":
                #注释及无意义符号
                if self.GetCharacter() == "\\":
                    self.PopCharacter()
                    if self.GetCharacter() == "\\":
                        lineCount += self.s_musicScore[:self.s_musicScore.find("\\\\")].count("\n")
                        self.PopCharacter(self.s_musicScore.find("\\\\") + 2)
                    else:
                        raise ValueError("单个'\\'无意义")
                elif self.GetCharacter() == ";":
                    self.PopCharacter(self.s_musicScore.find("\n"))
                elif self.GetCharacter() in l_uselessCharacter:
                    self.PopCharacter()
                #全局变量修改
                elif self.GetCharacter() == "$":
                    if b_lineNotEmpty:
                        raise ValueError("只能在一行的开头使用全局符")
                    #获取前项（需更改项）和后项（更改数值）
                    endIndex = self.s_musicScore.find(":")
                    former = self.s_musicScore[1:endIndex]
                    self.PopCharacter(endIndex + 1)
                    endIndex = self.s_musicScore.find("$")
                    latter = self.s_musicScore[:endIndex]
                    self.PopCharacter(endIndex + 1)
                    #处理
                    '''
                    <:start:stop:base
                    >:::
                    mfp ff<pp => Warning
                    ABCDEFG ### => Warning
                    all bbb => Warning
                    #b+-!^
                    
                    replace:H:A
                    
                    speed:num
                    baseStress:num
                    toneColour:piano
                    defalteRhyme:4
                    '''
                    if former == "<" or former == ">":
                        tL = latter.split(":")
                        if len(tL) != 3:
                            raise ValueError("更改项" + str(latter) + "不正确，应为三个用':'分隔的正数")
                        try:
                            for i in range(len(tL)):
                                tL[i] = float(tL[i])
                                if tL[i] < 0:
                                    raise ValueError
                        except Exception as e:
                            raise ValueError("更改项" + str(latter) + "不正确，应为三个用':'分隔的正数")
                        for i in range(len(tL)):
                            if tL[i] != "":
                                g.d_stressTable[former][i] = tL[i]
                    elif former in g.d_stressTable:
                        try:
                            latter = float(latter)
                            if latter < 0:
                                raise ValueError
                        except Exception as e:
                            raise ValueError("更改项" + str(latter) + "不正确，应为一个正数")
                        for i in g.l_stress[g.l_stress.index(former) + 1:]:
                            if g.d_stressTable[i] < latter:
                                g.Warning("试图设置的" + former + "对应的'" + latter + "'大于" + i + "对应的'" + g.d_stressTable[i] + "'", lineCount)
                        for i in g.l_stress[:g.l_stress.index(former)]:
                            if g.d_stressTable[i] > latter:
                                g.Warning("试图设置的" + former + "对应的'" + latter + "'小于" + i + "对应的'" + g.d_stressTable[i] + "'", lineCount)
                        g.d_stressTable[former] = latter
                    elif former in g.d_controlCharacter:
                        if latter == "_":
                            g.d_controlCharacter[former].clear()
                        else:
                            bNot = False
                            if latter[0] == "_":
                                bNot = True
                                latter = latter[1:]
                            if latter in g.l_controlCharacter or latter in g.d_pitchCharacter:
                                if bNot:
                                    g.d_controlCharacter[former].remove(latter)
                                    if latter in g.d_controlCharacter[former]:
                                        g.Warning("'" + latter + "'存在多个，现在" + former + "仍旧对应" + str(g.d_controlCharacter[former].count(latter)) + "个" + latter, lineCount)
                                else:
                                    if latter in g.d_controlCharacter[former]:
                                        g.Warning("'" + latter + "'已存在，现在" + former + "已对应" + str(g.d_controlCharacter[former].count(latter) + 1) + "个" + latter, lineCount)
                                    g.d_controlCharacter[former].append(latter)
                            else:
                                raise ValueError("'" + latter + "'不是正确的控制符")
                    elif former == "speed":
                        try:
                            latter = int(latter)
                            if latter < 0:
                                raise ValueError
                        except Exception as e:
                            raise ValueError("更改项" + str(latter) + "不正确，应为一个正整数")
                        if latter > self.warningMaxSpeed:
                            g.Warning("速度" + str(latter) + "可能过快", lineCount)
                        g.d_basicData[former] = latter
                    elif former == "baseStress":
                        try:
                            latter = float(latter)
                            if latter < 0:
                                raise ValueError
                        except Exception as e:
                            raise ValueError("更改项" + str(latter) + "不正确，应为一个正数")
                        if latter > self.warningMaxStress:
                            g.Warning("力度" + str(latter) + "可能过大", lineCount)
                        if latter < self.warningMinStress:
                            g.Warning("力度" + str(latter) + "可能过小", lineCount)
                        g.d_basicData[former] = latter
                    elif former == "toneColour":
                        if latter not in d_toneColour:
                            s = ""
                            for name in d_toneColour:
                                s += name + "、"
                            s = s[:-1]
                            raise ValueError("更改项" + str(latter) + "不正确，应为" + s + "中的一个")
                        if g.d_state["toneColour"]:
                            g.Warning("音色已经设置过了，一个乐谱只能有一种音色，这将会导致当前乐谱的音色为" + latter, lineCount)
                        else:
                            g.d_state["toneColour"] = True
                        g.d_basicData[former] = latter
                    elif former == "defalteRhyme":
                        try:
                            latter = int(latter)
                            if latter < 0:
                                raise ValueError
                        except Exception as e:
                            raise ValueError("更改项" + str(latter) + "不正确，应为一个正整数")
                        if latter > self.warningMaxDefalteRhyme:
                            g.Warning("默认节奏" + str(latter) + "可能过快", lineCount)
                        g.d_basicData[former] = latter
                    elif former == "replace":
                        tL = latter.split(":", 1)
                        former = tL[0]
                        latter = tL[1]
                        if all([((i in former) or (i in latter)) for i in g.l_banReplace]):
                            raise ValueError("'$:><@'不能出现在替换表中")
                        if former in self.d_replace:
                            if self.d_replace[former] != latter:
                                g.Warning("替换列表中'%s'已经存在，对应字符将由'%s'替换为'%s'" % (former, self.d_replace[former], latter), lineCount)
                            else:
                                g.Warning("'%s'已经存在，对应字符已经是'%s'" % (former, latter), lineCount)
                        self.d_replace[former] = latter
                    elif former == "unreplace":
                        tL = latter.split(":", 1)
                        former = tL[0]
                        latter = tL[1]
                        if former not in self.d_replace:
                            raise ValueError("替换列表中找不到'%s'" % (former))
                        elif self.d_replace[former] != latter:
                            raise ValueError("替换列表中'%s'并不对应字符'%s'，而是对应'%s'" % (former, latter, self.d_replace[former]))
                        self.d_replace.pop(former)
                    else:
                        raise ValueError("全局符关键词'" + former + "'不正确")
                #音高
                elif self.GetCharacter() in g.l_pitchStart:
                    #保存当前音符
                    if self.nowNote != None:
                        longestTime = self.SaveNote(lastNote, longestTime, l_nowNoteData, lineCount, l_nowSymbolPool)
                        lastNote = self.nowNote
                    #'当这一行有音符时才保存这一行'的布尔变量
                    b_lineNotEmpty = True
                    #读入
                    l_pitch = []
                    while self.GetCharacter() in g.l_pitchStart:
                        if self.GetCharacter() == "%":
                            l_pitch.append(self.GetCharacter())
                            self.PopCharacter()
                        elif self.GetCharacter() == "(":#音符块
                            self.PopCharacter()
                            tL = []
                            while self.GetCharacter() in g.d_pitchTable:
                                #生成
                                currentNote = MusicalNote(pitchName = self.GetCharacter(), line = lineCount)
                                self.PopCharacter()
                                #设置音高偏移
                                while self.GetCharacter() in g.d_pitchCharacter:
                                    currentNote.pitch += g.d_pitchCharacter[self.GetCharacter()]
                                    self.PopCharacter()
                                for i in g.d_controlCharacter[currentNote.pitchName]:
                                    if i in g.d_pitchCharacter:
                                        currentNote.pitch += g.d_pitchCharacter[i]
                                for i in g.d_controlCharacter["all"]:
                                    if i in g.d_pitchCharacter:
                                        currentNote.pitch += g.d_pitchCharacter[i]
                                #保存
                                tL.append(currentNote)
                            if self.GetCharacter() != ")":
                                raise ValueError("音高定义不正确")
                            self.PopCharacter()
                            #块保存
                            l_pitch.append(tL)
                        elif self.GetCharacter() in g.d_pitchTable:#普通音符
                            #生成
                            currentNote = MusicalNote(pitchName = self.GetCharacter(), line = lineCount)
                            self.PopCharacter()
                            #设置音高偏移
                            while self.GetCharacter() in g.d_pitchCharacter:
                                currentNote.pitch += g.d_pitchCharacter[self.GetCharacter()]
                                self.PopCharacter()
                            for i in g.d_controlCharacter[currentNote.pitchName]:
                                if i in g.d_pitchCharacter:
                                    currentNote.pitch += g.d_pitchCharacter[i]
                            for i in g.d_controlCharacter["all"]:
                                if i in g.d_pitchCharacter:
                                    currentNote.pitch += g.d_pitchCharacter[i]
                            #保存
                            l_pitch.append(currentNote)
                    #前中后区分
                    if "%" not in l_pitch:#不作区分
                        former = []
                        latter = []
                        between = []
                        for i in l_pitch:
                            if isinstance(i, list):
                                for note in i:
                                    between.append(note)
                            else:
                                between.append(i)
                    else:
                        index = l_pitch.index("%")
                        former = l_pitch[:index]
                        between = l_pitch[index + 1]
                        latter = l_pitch[index + 2:]
                    count = len(former) + len(latter)
                    if count > self.maxAppoggiaturaCount:
                        raise ValueError("前后倚音数量超过%d" % self.maxAppoggiaturaCount)
                    #保存前倚音
                    time = 240/g.d_basicData["speed"]/self.defaultAppoggiaturaSpeed
                    for note in former:
                        if isinstance(note, MusicalNote):#是音符
                            note.Set({"stress":self.defaultAppoggiaturaRelativeStress*g.d_basicData["stress"], "silentEnd":0, "time":time})
                            l_outputMusicScore.append([nowTime, [note]])
                        else:#是音符列表
                            for realNote in note:
                                realNote.Set({"stress":self.defaultAppoggiaturaRelativeStress*g.d_basicData["stress"], "silentEnd":0, "time":time})
                            l_outputMusicScore.append([nowTime, note])
                        nowTime += time
                    #保存当前音
                    if isinstance(between, MusicalNote):#是音符
                        self.nowNote = between
                    else:#是音符列表
                        self.nowNote = between.pop(0)
                        g.l_chordNotes = between
                    self.nowNote.time -= count*time
                    self.nowNote.stress = g.d_basicData["stress"]
                    #保存后倚音
                    g.l_backAppoggiatura = latter
                #行尾
                elif self.GetCharacter() == "\n":
                    #保存
                    if b_lineNotEmpty:
                        #保存当前音符
                        if self.nowNote != None:
                            longestTime = self.SaveNote(lastNote, longestTime, l_nowNoteData, lineCount, l_nowSymbolPool)
                            lastNote = self.nowNote
                            #添加所有音符名
                            l_nowLineNoteName = [note.pitchName for note in l_nowNoteData]
                            l_nowLineNoteName.append("all")
                            for pitchName in l_nowLineNoteName:
                                for controlCharacter in g.d_controlCharacter[pitchName]:
                                    if controlCharacter in g.l_lineControlCharacter:
                                        g.d_state[controlCharacter] = True
                            #布尔
                            bTieCorrection = False
                            #连音符的时长修正
                            if g.d_state["&"]:
                                bTieCorrection = True
                                g.d_state["&"] = False
                            #区分结尾计时和正常模式
                            if g.d_state["}"]:
                                g.d_state["}"] = False
                                #按节奏长短从长到短排序
                                l_nowNoteData.sort(key = self.SortingFunction_1, reverse = True)
                                #下面是以结尾计时切分的主逻辑
                                #每一次循环的上一个节奏
                                lastNoteTime = l_nowNoteData[0].time
                                nowNoteTime = 0
                                while l_nowNoteData != []:
                                    #暂存当前的同一个节奏的所有音符
                                    l_newNoteData = []
                                    nowNote = l_nowNoteData[0]
                                    nowNoteTime = nowNote.time
                                    #上一次的节奏减去这一次的节奏就是上下两个节奏群的差值，这个差值就是演奏时前后的音的演奏间隔，所以给nowTime增加的是这个差值
                                    nowTime += lastNoteTime - nowNoteTime
                                    while nowNote.time == nowNoteTime:
                                        #将先前的音符移动到暂存的list里
                                        l_newNoteData.append(l_nowNoteData.pop(0))
                                        #原来的写法nowNote = l_nowNoteData[0]#当本行只有一个音符时会在这里报错，所以增加一个空行检测，这样结果就和正常模式一模一样了
                                        if l_nowNoteData != []:
                                            nowNote = l_nowNoteData[0]
                                        else:
                                            break
                                    #类似正常模式
                                    #l_outputMusicScore.append([nowTime, l_newNoteData])
                                    if bTieCorrection and (nowTime >= self.tiesTime):
                                        for note in l_newNoteData:
                                            note.silentEnd = 0
                                            note.tiesTime = self.tiesTime
                                        l_outputMusicScore.append([nowTime - self.tiesTime, l_newNoteData])
                                    else:
                                        l_outputMusicScore.append([nowTime, l_newNoteData])
                                    lastNoteTime = nowNoteTime
                                nowTime += nowNoteTime
                            #正常模式
                            else:
                                #l_outputMusicScore.append([nowTime, l_nowNoteData])
                                if bTieCorrection and (nowTime >= self.tiesTime):
                                    for note in l_nowNoteData:
                                        note.silentEnd = 0
                                        note.tiesTime = self.tiesTime
                                    l_outputMusicScore.append([nowTime - self.tiesTime, l_nowNoteData])
                                else:
                                    l_outputMusicScore.append([nowTime, l_nowNoteData])
                                nowTime += longestTime
                            bTieCorrection = False
                        #保存后倚音
                        #l_tempNowNoteData = []
                        time = 240/g.d_basicData["speed"]/self.defaultAppoggiaturaSpeed
                        for note in g.l_backAppoggiatura:
                            if isinstance(note, MusicalNote):#是音符
                                note.Set({"stress":self.defaultAppoggiaturaRelativeStress*g.d_basicData["stress"], "silentEnd":0, "time":time})
                                l_outputMusicScore.append([nowTime, [note]])
                            else:#是音符列表
                                for realNote in note:
                                    realNote.Set({"stress":self.defaultAppoggiaturaRelativeStress*g.d_basicData["stress"], "silentEnd":0, "time":time})
                                l_outputMusicScore.append([nowTime, note])
                            nowTime += time
                        #初始化
                        b_lineNotEmpty = False
                        self.nowNote = None
                        l_nowNoteData = []
                        longestTime = 0
                    self.s_currentPopedCharacters = ""
                    #去掉这个换行
                    self.s_musicScore = self.s_musicScore[1:]
                    lineCount += 1
                #节奏
                elif self.GetCharacter() in g.l_belongToRhymth:
                    if self.nowNote == None:
                        raise ValueError("在定义音高前定义节奏")
                    #初始化
                    nowRhythm = ""
                    #读入
                    while self.GetCharacter() in g.l_belongToRhymth:
                        nowRhythm += self.GetCharacter()
                        self.PopCharacter()
                    #附点处理
                    nowRhythm = nowRhythm.replace(".","*2/3")
                    #计算
                    try:
                        l_nowRhythm = self.Split_noLoss(nowRhythm, "+-")
                        for i in range(len(l_nowRhythm)):
                            if l_nowRhythm[i] != "+" and l_nowRhythm[i] != "-":
                                l_nowRhythm[i] = str(1/eval(l_nowRhythm[i]))
                        time = eval("".join(l_nowRhythm))*240/g.d_basicData["speed"]
                    except Exception as e:
                        raise ValueError("节奏格式错误，无法计算\n" + str(e))
                    if time <= 0:
                        raise ValueError("节奏必须大于0")
                    if time <= 0.1:
                        g.Warning("时长'" + str(time) + "'过小", lineCount)
                    #收尾
                    self.nowNote.time += time
                    if self.nowNote.time > longestTime:
                        longestTime = self.nowNote.time
                #以结尾计时
                elif self.GetCharacter() == "}":
                    if b_lineNotEmpty:
                        g.Warning("'}'将在本行前生效，这种写法可能会引起歧义", lineCount)
                    g.d_state["}"] = True
                    self.PopCharacter()
                #与上一个音丝滑连接
                elif self.GetCharacter() == "&":
                    if self.GetCharacter() != "\n":
                        g.Warning("'&'将对本行生效，这种写法可能会引起歧义", lineCount)
                    g.d_state["&"] = True
                    self.PopCharacter()
                #单控制符
                elif self.GetCharacter() in g.l_controlCharacter:
                    if self.nowNote == None:
                        raise ValueError("在定义音高前使用单控制符")
                    while self.GetCharacter() in g.l_controlCharacter:
                        l_nowSymbolPool.append(self.GetCharacter())
                        self.PopCharacter()
                #力度记号
                elif self.GetCharacter() in g.l_stressSymbol:
                    tL = []
                    while self.GetCharacter() in g.l_stressSymbol:
                        tL.append(self.GetCharacter())
                        self.PopCharacter()
                    stress = "".join(tL)
                    if stress in g.d_stressTable:
                        g.d_basicData["stress"] = g.d_stressTable[stress]
                        if g.d_state["<"]:
                            g.Warning("无法在渐强区间内控制力度，本处力度记号'" + stress + "'无效", lineCount)
                        elif g.d_state[">"]:
                            g.Warning("无法在渐弱区间内控制力度，本处力度记号'" + stress + "'无效", lineCount)
                    else:
                        raise ValueError("'" + stress + "'不是正确的力度记号")
                #长效控制符
                elif self.GetCharacter() in g.l_longControlCharacter:
                    if b_lineNotEmpty:
                        g.Warning("长效控制符'" + self.GetCharacter() + "'将在本行前生效，这种写法可能会引起歧义", lineCount)
                    l_outputMusicScore.append(self.GetCharacter())
                    if g.d_state["<"] and self.GetCharacter() == ">" or g.d_state[">"] and self.GetCharacter() == "<":
                        raise ValueError("渐强与渐弱不能同时存在")
                    if g.d_state[self.GetCharacter()]:
                        if self.s_musicScore.find(self.GetCharacter()) == -1:
                            raise ValueError("长效控制符'" + self.GetCharacter() + "'定义未结束")
                        g.d_state[self.GetCharacter()] = False
                    else:
                        g.d_state[self.GetCharacter()] = True
                    self.PopCharacter()
                #反复
                elif self.GetCharacter() == "[":
                    #读入
                    endIndex1 = self.s_musicScore.find(":")
                    endIndex2 = self.s_musicScore.find("]")
                    if endIndex1 < endIndex2:#定义模式
                        name = self.s_musicScore[1:endIndex1]
                        self.PopCharacter(endIndex1 + 1)
                        #记录入反复函数列表
                        if name in g.l_funcNames:
                            g.Warning("反复名'" + name + "'已存在，将会覆盖", lineCount)
                        else:
                            g.l_funcNames.append(name)
                        if b_lineNotEmpty:
                            g.Warning("反复'" + name + "'将在本行前开始定义，这种写法可能会引起歧义", lineCount)
                        #暂时加入主乐谱且进行是否发音判断
                        if self.GetCharacter() == "!":
                            name = "!" + name
                            self.PopCharacter()
                        l_outputMusicScore.append(name)
                    else:#使用模式
                        name = self.s_musicScore[1:endIndex2]
                        self.PopCharacter(endIndex2 + 1)
                        if name in g.l_funcNames:
                            #暂时加入主乐谱
                            l_outputMusicScore.append("_" + name)
                        else:
                            raise ValueError("反复名'" + name + "'未定义")
                        if b_lineNotEmpty:
                            g.Warning("反复'" + name + "'将在本行前生效，这种写法可能会引起歧义", lineCount)
                elif self.GetCharacter() == ":":
                    #读入
                    endIndex = self.s_musicScore.find("]")
                    name = self.s_musicScore[1:endIndex]
                    self.PopCharacter(endIndex + 1)
                    if name in g.l_funcNames:
                        l_outputMusicScore.append(name)
                    else:
                        raise ValueError("反复名'" + name + "'不存在", lineCount)
                    if b_lineNotEmpty:
                        g.Warning("反复'" + name + "'将在本行前结束定义，这种写法可能会引起歧义", lineCount)
                else:
                    raise ValueError("未知字符：" + self.GetCharacter())
        except Exception as e:
            from cli import c
            c.Say("行:" + str(lineCount) + "\n在处理'" + self.s_currentPopedCharacters + self.s_musicScore[:self.s_musicScore.find("\n")] + "'时发生错误，详细信息：")
            raise e
        l_outputMusicScore = self.WindUp(l_outputMusicScore)
        '''
        for line in l_outputMusicScore:
            tL = [line[0]]
            for i in line[1]:
                tL.append(str(i))
            pprint(tL)
        '''
        l_outputMusicScore.append(g.d_basicData["toneColour"])
        return l_outputMusicScore

    def SymbolProcessing(self, l_symbolPool, note):
        #   #b^!
        for i in l_symbolPool:
            if i == "!":
                note.stress *= self.RelativeStrengthOfStress
            elif i == "^":
                if note.time > self.DefaultStaccatoDuration:
                    note.silentEnd = note.time - self.DefaultStaccatoDuration

    def SaveNote(self, lastNote, longestTime, l_nowNoteData, lineCount, l_nowSymbolPool):
        #各种检查
        d_examination = {
        "^":l_nowSymbolPool.count("^"),
        "!":l_nowSymbolPool.count("!"),
        }
        for i in d_examination:
            if d_examination[i] > 1:
                g.Warning("'" + i + "'的个数多于一个，将尝试应用", lineCount)
        #应用简化
        if self.nowNote.time <= 0:
            try:
                self.nowNote.Set(lastNote.SimpleContent())
            except Exception:
                raise ValueError("不能在第一个音使用简化")
            if self.nowNote.time > longestTime:
                longestTime = self.nowNote.time
        #和弦音保存
        for nowNote in g.l_chordNotes:
            nowNote.Set(self.nowNote.Content())
            self.SymbolProcessing(l_nowSymbolPool, nowNote)
            l_nowNoteData.append(nowNote)
        g.l_chordNotes.clear()
        #加上全局符号部分处理当前音的控制符
        self.SymbolProcessing(l_nowSymbolPool, self.nowNote)
        #保存
        l_nowNoteData.append(self.nowNote)
        l_nowSymbolPool.clear()
        return longestTime

    def WindUp(self, l_musicScore):
        #踏板
        index = 0
        while index < len(l_musicScore):
            line = l_musicScore[index]
            if line == "@":
                l_musicScore.pop(index)
                #搜索最终时长
                index2 = index
                while l_musicScore[index2] != "@":
                    index2 += 1
                l_musicScore.pop(index2)
                index2 -= 1
                while not isinstance(l_musicScore[index2], list):
                    index2 -= 1
                lastTime = 0
                for i in l_musicScore[index2][1]:
                    if i.time > lastTime:
                        lastTime = i.time
                lastTime += l_musicScore[index2][0]
                #设置每一行的时长
                index3 = index
                while index3 < index2:
                    if isinstance(l_musicScore[index3], list):
                        for note in l_musicScore[index3][1]:
                            note.time = lastTime - l_musicScore[index3][0]
                    index3 += 1
            index += 1
        #渐强/渐弱
        index = 0
        while index < len(l_musicScore):
            line = l_musicScore[index]
            if line == ">" or line == "<":
                nowState = line
                l_musicScore.pop(index)
                #搜索最终位置
                index2 = index + 1
                nowLine = l_musicScore[index2]
                if nowState == ">":
                    while l_musicScore[index2] != ">":
                        index2 += 1
                elif nowState == "<":
                    while l_musicScore[index2] != "<":
                        index2 += 1
                l_musicScore.pop(index2)
                index2 -= 1
                while not isinstance(l_musicScore[index2], list):
                    index2 -= 1
                #搜索数量
                index3 = index
                count = 0
                l_index = []
                while index3 <= index2:
                    if isinstance(l_musicScore[index3], list):
                        count += 1
                        l_index.append(index3)
                    index3 += 1
                #生成并设置
                start = g.d_stressTable[nowState][0]
                stop = g.d_stressTable[nowState][1]
                base = g.d_stressTable[nowState][2]
                tL = np.logspace(0.3, 1.5, base = 2 ,num = count, endpoint = True, dtype = float)
                for i in range(count):
                    for note in l_musicScore[l_index[i]][1]:
                        note.stress *= tL[i]
            index += 1
        #反复
        index = 0
        while index < len(l_musicScore):
            line = l_musicScore[index]
            if isinstance(line, str):
                l_musicScore.pop(index)
                #是否发音
                if line[0] == "!":
                    bNotSound = True
                    name = line[1:]
                else:
                    bNotSound = False
                    name = line
                #提取数据
                index2 = index
                l_func = []
                while l_musicScore[index2] != name:
                    if isinstance(l_musicScore[index2], list):
                        if not bNotSound:
                            l_func.append(l_musicScore[index2])
                        else:
                            l_func.append(l_musicScore.pop(index2))
                            index2 -= 1
                    if index2 > len(l_musicScore):
                        raise ValueError("反复'" + name + "'定义未结束")
                    index2 += 1
                l_musicScore.pop(index2)
                #获取后一项时间
                b = False
                while not isinstance(l_musicScore[index2], list):
                    index2 += 1
                    if index2 > len(l_musicScore):
                        b = True
                        break
                if b:#没有后一项
                    continue
                afterTime = l_musicScore[index2][0]
                #不发音后方时间校正
                if bNotSound:
                    Dvalue = afterTime - l_func[0][0]
                    index2 = index
                    while index2 < len(l_musicScore):
                        if isinstance(l_musicScore[index2], list):
                            l_musicScore[index2][0] -= Dvalue
                        index2 += 1
                #替换
                index2 = index
                while index2 < len(l_musicScore):
                    if isinstance(l_musicScore[index2], str):
                        if l_musicScore[index2][0] == "!":
                            name2 = l_musicScore[index2][1:]
                        else:
                            name2 = l_musicScore[index2]
                        if name2 == name:
                            break
                        if l_musicScore[index2][0] == "_" and l_musicScore[index2][1:] == name:#需要插入
                            l_musicScore.pop(index2)
                            #插入部分时间校正
                            latterTime = l_musicScore[index2][0]
                            Dvalue = latterTime - l_func[0][0]
                            l_insert = []
                            for line in l_func:
                                l_insert.append([line[0] + Dvalue, line[1]])
                            #插入部分后方时间校正
                            Dvalue = afterTime + Dvalue - latterTime
                            l_append = []
                            for line in l_musicScore[index2:]:
                                if isinstance(line, list):
                                    l_append.append([line[0] + Dvalue, line[1]])
                                else:
                                    l_append.append(line)
                            l_musicScore = l_musicScore[:index2] + l_insert + l_append
                    index2 += 1
            index += 1
        '''
        tL = []
        for a in l_musicScore:
            tL2 = []
            if isinstance(a, list):
                for b in a[1]:
                    tL2.append(b.TestContent())
                tL.append([a[0], tL2])
            else:
                tL.append(a)
        pprint(tL)
        '''
        return l_musicScore
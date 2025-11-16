import numpy as np
import wave
from pathlib import Path as CreatPath
from progress import progressBar
from cli import c
from global_state import g, lg2

class SoundCreate():
    def __init__(self, d_toneColour):
        self.d_samplePeak2format = {
            1:"b",#量化位数为8
            2:"h",#量化位数为16
            4:"l",#量化位数为32
            8:"q",#量化位数为64
            }
        self.d_toneColour = {}
        self.l_allSoundArr = {}
        self.ToneColourLoad(d_toneColour)
        self._maxLoud = 4
        self._minLoud = -4
        self.d_preTone = {}
        #低于-88的声音会截掉，变为无声
        self.pitchLowLimit = -88

    def CreatLoudness(self, length):
        #生成响度列表
        '''
        #大声时长
        loudTime = 0.5
        #衰减倍数
        multiple = 1.5
        #起始声响(倍数的x次方)
        start = 2
        #维持声响(倍数的x次方)
        stop = -1.5
        #开始处理
        loudGroups = int(loudTime * f_baseNum * self.rate / self.baseSampleNum)
        stableGroups = groupsNum - loudGroups
        if stableGroups > 0:
            #试图拟真的响度
            arr_loudness_loud = np.logspace(start, stop, base = multiple, num = loudGroups, endpoint = True, dtype = float)
            arr_loudness_stable = np.logspace(stop, stop - 7, base = multiple, num = stableGroups, endpoint = True, dtype = float)
            arr_loudness = np.concatenate((arr_loudness_loud, arr_loudness_stable))/(1.1**(pitch/12))
        else:
            #测试使用的响度
            arr_loudness = np.logspace(0.5, -4, base = 2, num = groupsNum, endpoint = True, dtype = float)
        '''
        return np.logspace(self._maxLoud, self._minLoud, base = 2, num = length, endpoint = True, dtype = float)

    def CreateDistinctiveSound(self, pitch = 0, lastTime = 3, stress = 1, line = 0):
        #===================================初始化
        #设置基本音
        minDvalue = int("9"*10)
        minOffset = None
        for offset in self.d_currentToneColour:
            if abs(offset - pitch) < minDvalue:
                minDvalue = abs(offset - pitch)
                minOffset = offset
        if minOffset == None:
            raise ValueError("无法找到匹配的音色信息")
        else:
            arr_baseWaveData = self.d_currentToneColour[minOffset]["arr_baseWaveData"]
            baseSampleNum = self.d_currentToneColour[minOffset]["baseSampleNum"]
            self.rate = self.d_currentToneColour[minOffset]["rate"]
        #低于self.pitchLowLimit的声音会截掉，变为无声
        if pitch < self.pitchLowLimit:
            return np.zeros(int(lastTime*self.rate))
        f_baseNum = 2**(pitch/12)
        #数据预处理，生成时长正确的基本array
        #需求时值 乘以 采样频率，得到真正的采样点个数，与下面的区别是下面的组数是根据音高预留好长度的，而这个没有
        needSamplePointNum = int(lastTime * self.rate)
        #连一个音色波形都用不到，太短了
        if needSamplePointNum / baseSampleNum < 2:
            g.indentationCount = 0
            c.Say("needSamplePointNum:", needSamplePointNum)
            c.Say("baseSampleNum:", baseSampleNum)
            raise ArithmeticError("时值过短 或 音高过低，有可能是因为试图将时长短于4分音符的音符增加装饰音")
        #需求时值 乘以 音调偏移得到的是 为防止后面提高音调或降低音调增减采样点的 预留长度，除以的是总采样点个数（即单个周期的时长），再乘以采样率，得到的便是周期组数
        groupsNum = int(lastTime*f_baseNum/baseSampleNum*self.rate)
        #存储最大值方便后面修正响度
        maxNum = arr_baseWaveData.max()
        #minNum = arr_baseWaveData.min()
        arr_nowData = arr_baseWaveData
        #"""
        #===================================初始随动
        times = int(f_baseNum)
        if times in self.d_currentPreTone:
            arr_nowData = self.d_currentPreTone[times]
        else:
            m = 0
            for i in self.d_currentPreTone:
                if i > m:
                    m = i
                    arr_nowData = self.d_currentPreTone[i]
            i_longer = 10
            for i in range(times-m):
                b0 = np.array([arr_nowData[0]])
                arr_nowData = (arr_nowData + np.zeros((i_longer, arr_nowData.size))).flatten()
                for i in range(len(arr_nowData)):
                    b0 = np.append(b0, b0[i] + (arr_nowData[i] - b0[i])/10)
                b0 = b0[1:]
                b0 = b0[-int(b0.size*(1/i_longer)):]
                nowMaxNum = max(b0)
                #响度修正
                if nowMaxNum < maxNum:
                    arr_nowData = b0*(maxNum / nowMaxNum)
                else:
                    arr_nowData = b0
            self.d_currentPreTone[times] = arr_nowData
        #平均值校正
        arr_nowData = arr_nowData-np.mean(arr_nowData)
        #"""
        #===================================生成数组
        #扩大，生成数据
        z = np.zeros((groupsNum, arr_nowData.size))
        nowData = z + arr_nowData
        totalSampleNum = nowData.size
        #平铺（因为原形式是按周期分array存放，这样就改成按采样点存放）
        nowData = nowData.flatten()
        #===================================音调处理
        if f_baseNum > 1:#比do高
            #跳过不需要的采样点的间隔
            f_interval = totalSampleNum/needSamplePointNum
            #生成所有需要的采样点的索引，以array形式保存
            l_needSamplePoint = np.array([int(f_interval*num) for num in range(needSamplePointNum)])
            #切片是花式索引，选 在l_needSamplePoint里的行 切出来赋值
            nowData = nowData[l_needSamplePoint]
        elif f_baseNum < 1:#比do低
            #应有的采样点数 减去 减少后采样点数 得到的是 需要增加的采样点的个数
            addSamplePointNum = needSamplePointNum - totalSampleNum
            #增加采样点的间隔
            f_interval = totalSampleNum/addSamplePointNum
            #预查找循环可以应付需要添加多个音的情况
            #（已）添加的采样点个数
            num = 0
            lastNum = 0
            #加入采样点的索引位置
            index = 0
            lastIndex = 0
            progressBar.AddPart(text = "低音生成", totalNum = addSamplePointNum)
            _t = __import__('time').time
            _t = _t()
            if f_interval > 1:
                while num != addSamplePointNum:
                    num += 1
                    index = int(f_interval*num)
                    realIndex = lastIndex + lastNum
                    nowData = np.insert(nowData, realIndex, (nowData[realIndex-1] + nowData[realIndex])/2)
                    lastIndex = index
                    lastNum = num
                    if __import__('time').time() - _t > 0.5:
                        progressBar.Update(num)
                        _t = __import__('time').time()
            else:#每次增加多个
                #每个中间数组的长度（向上取整）
                needInsertArrLength = 1 + int(1/f_interval)
                #当前添加位置
                realIndex = 0
                tL = []
                while num < addSamplePointNum:
                    #num => 本次总共需要添加多少个
                    while index == lastIndex:
                        num += 1
                        index = int(f_interval*num)
                    #Dvalue => 真正需要添加的采样点个数
                    Dvalue = num - lastNum
                    #生成中间数组，并补齐长度，不够的地方用9999999占位
                    arr_needInsert = np.linspace(nowData[realIndex-1], nowData[realIndex], num = Dvalue + 1, endpoint = False, dtype = float)[1:]
                    if arr_needInsert.size < needInsertArrLength:
                        arr_needInsert = np.concatenate((arr_needInsert, np.full((needInsertArrLength - arr_needInsert.size), int("9"*7))))
                    #保存
                    tL.append(arr_needInsert)
                    #为下一次循环初始化
                    realIndex += 1
                    lastIndex = index
                    lastNum = num
                    if __import__('time').time() - _t > 0.4:
                        progressBar.Update(num)
                        _t = __import__('time').time()
                tL.append(np.zeros(needInsertArrLength))
                firstArray = tL[0]
                tL = tL[1:]
                #将原数据与已生成的中间数组合并
                nowData = np.column_stack((nowData, np.vstack(tuple(tL)))).flatten()[:-1]
                nowData = np.concatenate((firstArray, nowData))
                #剔除占位的9999999
                nowData = nowData[nowData != int("9"*7)]
            progressBar.PopPart()
        #===================================随动
        #限制最小随动值
        maxTime = self.rate*4
        if nowData.size > maxTime:
            time = maxTime
            b = True
        else:
            time = nowData.size
            b = False
        #k 是随着音高增加使随动强度增加的增长率
        k = 20
        #y0 是在音高为中央C时的最大随动分母
        y0 = 10
        #y 是最大随动分母
        if f_baseNum > 1:
            y = k*(f_baseNum-1)+y0
        else:
            y = y0
        #生成从1到y的指数增长的数列（对应分母）
        b1 = np.logspace(0, np.log(y) / lg2, base = 2, num = time, endpoint = True, dtype = float)
        #长度修正
        if b:
            b1 = np.concatenate((b1, np.linspace(y,y, num = nowData.size - time, dtype = float)))
        '''
                    a  - b
                     n    n-1
        b  = b    + ——————————
         n    n-1       10(或其他数)
                 
        '''
        b0 = [nowData[0]]
        for i in range(nowData.size):
            b0.append(b0[i] + (nowData[i] - b0[i])/b1[i])
        arr_smooth = np.array(b0)[1:]
        '''
        arr_smooth = [(b0[i] + (nowData[i] - b0[i])/b1[i]) for i in range(nowData.size)]
        nowData = np.array(b0)[1:] * (3/2)
        '''
        arr_smooth *= stress
        #===================================响度修正
        #'''
        #arr_loudness = self.CreatLoudness(self.rate, baseSampleNum)
        arr_loudness = self.CreatLoudness(self.rate*3)
        if arr_loudness.size > arr_smooth.size:
            arr_loudness = arr_loudness[:arr_smooth.size]
        #elif arr_loudness.size < arr_smooth.size:
        else:
            arr_loudness = np.concatenate((arr_loudness, np.linspace(2**-5, 2**-5, num = arr_smooth.size - arr_loudness.size, endpoint = True, dtype = float)))
        """
        #压低音量
        #这是根据1.wav生成的超过响度的音调（如DO---）检查其最响值为 原音高*2.3 （再高就会超出32位整形能表示的范围），得到的数值
        testNum = 2.3
        tooLoudIndex = arr_loudness[np.where(arr_loudness > testNum)].size
        arr_loudness = np.concatenate((np.linspace(testNum, testNum, num = tooLoudIndex, endpoint = True, dtype = float), arr_loudness[tooLoudIndex:]))
        #"""
        arr_smooth *= arr_loudness
        #'''
        '''
        #当前频率下单个周期长度
        currentGroupLength = int(baseSampleNum/f_baseNum)
        #设置起始点响度
        firstNum = max(nowData[:currentGroupLength]) * 2**self._maxLoud
        start = firstNum / max(arr_smooth[:currentGroupLength])
        #print("start:", firstNum / max(arr_smooth[:currentGroupLength]))
        #限制音量减小段时长
        length = 4
        #音高大于高音区时减少音量减小段时长
        if f_baseNum > 2:
            length = int(length/f_baseNum*self.rate)
        else:
            length = int(length*self.rate)
        standardLength = int(0.2 * self.rate)
        arr_standardLoud = self.CreatLoudness(length)
        currentLength = 0
        arr_correct = np.array([])
        while currentLength <= nowData.size:
            currentLength += standardLength
            index1 = currentLength-standardLength
            index2 = currentLength
            if index2 > nowData.size:
                index2 = nowData.size-1
            print(index1 == index2)
            #currentData：1、2 分别对应正在处理的一块数据的头所属的音频周期和尾所属的音频周期
            currentData1 = nowData[(index1//currentGroupLength) * currentGroupLength  :  (index1//currentGroupLength+1) * currentGroupLength]
            currentData2 = nowData[(index2//currentGroupLength) * currentGroupLength  :  (index2//currentGroupLength+1) * currentGroupLength]
            print("currentData1 == currentData2!!!!:",currentData1 == currentData2)
            #where：1、2 分别对应正在处理的一块数据的头所属的音频周期和尾所属的音频周期各自的最大值，的位置，这是源数据的两头最大值位置
            where1 = np.where(currentData1 == max(currentData1))[0][0] + index1-currentGroupLength
            where2 = np.where(currentData2 == max(currentData2))[0][0] + index2-currentGroupLength
            if where1 > arr_standardLoud.size:
                loud1 = arr_standardLoud.size-1
            else:
                loud1 = where1
            if where2 > arr_standardLoud.size:
                loud2 = arr_standardLoud.size-1
            else:
                loud2 = where2
            print("where1 == where2:",where1 == where2)
            realLoud1 = arr_standardLoud[loud1] * nowData[where1]
            realLoud2 = arr_standardLoud[loud2] * nowData[where2]
            start = realLoud1 / arr_smooth[where1]
            end = realLoud2 / arr_smooth[where2]
            print("end == start:",end == start)
            arr_correct = np.concatenate((arr_correct,  np.logspace(start / lg2, end / lg2, base = 2, num = index2 - index1, endpoint = True, dtype = float)))
        arr_correct = np.append(arr_correct, arr_correct[-1])
        """
        #制造一个起音
        length = 2*currentGroupLength
        arr_correct = np.concatenate((np.linspace(2, 5, num = length), arr_correct[length:]))
        """
        arr_smooth = arr_correct
        #收尾:力度 * 随动后数据 * 修正数组（修正为以原响度起始、结尾的响度数组，并且非线性）
        #arr_smooth = arr_smooth * arr_correct
        #'''
        #===================================抖动(生成幅度减小的宏观摇摆)
        """
        #单周期采样点个数
        T = baseSampleNum
        #音高倍数
        f = f_baseNum
        #正弦波增加部分的周期数
        n = 10
        l_shake = [(np.sin(    (np.pi*x / 2*n*T) ** (1 - (1/f))    )   *   (x / n*T)**(-1/f)   *   0.01) for x in range(1,nowData.size)]
        #           ————————————————————————————————————————————————       ——————————————————      —————
        #            |                                                       |                       |
        #            |                                                       |                       |
        #            ->生成渐渐拉长的正弦波，主要利用的是指数函数                ->生成渐小的指数函数      ->纵坐标放大，数字看着调
        '''
        l_shake.insert(0, 0)

        '''
        for x in range(nowData.size):
            np.sin(    (np.pi*x / 2*n*T) ** (1 - (1/f))    )   *   (x / n*T)**(-1/f)   *   f*10
        '''
        """
        #nowData = np.array(l_shake) + arr_smooth
        #===================================收尾
        nowData = arr_smooth
        #四舍五入
        nowData = np.around(nowData, 0)
        return nowData

    def PitchNameNumTransfer(self, object_input, mode):
        if mode == "toInt":
            if isinstance(object_input, int):
                return object_input
            elif isinstance(object_input, str):
                if all([(i in g.l_numbers) or (i == "-") for i in list(object_input)]):
                    return int(object_input)
                else:
                    b = False
                    if object_input[0] in g.d_pitchTable:
                        output = g.d_pitchTable[object_input[0]]
                        object_input = object_input[1:]
                    else:
                        b = True
                    while (object_input != "") and (object_input[0] in g.d_pitchCharacter):
                        output += g.d_pitchCharacter[object_input[0]]
                        object_input = object_input[1:]
                    if object_input != "" or b:
                        raise ValueError("'" + object_input + "'不是正确的名称")
            else:
                raise ValueError("输入必须是字符串或整形数字")
        elif mode == "toStr":
            if isinstance(object_input, int):
                object_input = str(object_input)
            if isinstance(object_input, str) and all([(i in g.l_numbers) or (i == "-") for i in list(object_input)]):
                i_input = int(object_input)
                output = ""
                if i_input < 0:
                    while i_input < 0:
                        i_input += 12
                        output += "-"
                elif i_input > 11:
                    while i_input < 0:
                        i_input -= 12
                        output += "+"
                output = g.d_reversePitchTable[i_input] + output
            else:
                raise ValueError("输入必须是字符串或整形数字")
        else:
            raise ValueError("转换模式必须是toInt或toStr")
        return output

    def ToneColourLoad(self, object_src):
        if isinstance(object_src, str):
            path_src = CreatPath(object_src)
            d_src = {}
            if not path_src.is_dir():
                raise OSError("音色路径'%s'不存在" % str(path_src))
            l_src = [path_temp for path_temp in path_src.iterdir() if path_temp.is_dir()]
            if l_src == []:
                raise OSError("音色缺失，文件夹'%s'为空" % str(path_src))
            for path_toneColour in l_src:
                d_src[path_toneColour.stem] = str(path_toneColour)
        elif isinstance(object_src, dict):
            d_src = object_src
        else:
            raise ValueError("音色根对象必须是字符串或字典")
        #第一层结束
        for tone in d_src:
            if isinstance(d_src[tone], str):
                d_src[tone] = {"defalteName":d_src[tone]}
            elif not isinstance(d_src[tone], dict):
                raise ValueError("音色对象必须是字符串或字典")
            #第二层结束
            d_tone = d_src[tone]
            for object_offset in list(d_tone.keys()):
                if isinstance(object_offset, str):#值可能是文件夹包路径
                    try:#可以解析，值是单个文件
                        i_offset = self.PitchNameNumTransfer(object_offset, mode = "toInt")
                    except ValueError:#值是文件夹包路径，for读取
                        #检查1：文件夹
                        path_pack = CreatPath(d_tone[object_offset])
                        if not path_pack.is_dir():
                            raise NotADirectoryError("音色字典内键是字符串时对应的值应是文件夹路径")
                        #检查2：含.wav文件的文件夹
                        l_pack = list(path_pack.glob("*.wav"))
                        if l_pack == []:
                            raise FileNotFoundError("音色字典内键是字符串时对应的值应是：含有.wav文件的文件夹路径")
                        for path_wavFile in l_pack:
                            #检查3：文件名
                            try:
                                i_offset = self.PitchNameNumTransfer(path_wavFile.stem, mode = "toInt")
                            except ValueError:
                                g.Warning("文件%s的名称不可识别，将不读取其内容" % str(path_wavFile), "音色%s载入" % tone)
                                continue
                            #检查4：offset重复
                            if i_offset in d_tone:
                                raise KeyError("%s对应的音在音色字典中已存在，无法读取" % str(path_wavFile), "音色%s载入" % tone)
                            #最终读入
                            d_tone[i_offset] = str(path_wavFile)
                        d_tone.pop(object_offset)
                elif not isinstance(object_offset, int):
                    raise KeyError("音色字典内的键必须是字符串或整形数字")
        #第三层结束
        for name in d_src:
            d_name = {}
            for offset in d_src[name]:
                d_name[offset] = self.FileLoad(d_src[name][offset])
                #频率检查
                aimRate = 440*2**(offset/12)
                if int(d_name[offset]["rate"]/aimRate) != d_name[offset]["baseSampleNum"]:
                    txt1 = "偏移量（相对中央C）为" + str(offset) + "的频率应为" + str(int(aimRate)) + "Hz"
                    txt2 = "，在" + d_src[name][offset] + "文件（采样率为" + str(d_name[offset]["rate"]) + ")中应该对应约" + str(int(d_name[offset]["rate"]/aimRate)) + "个采样点"
                    txt3 = "，当前采样点数为" + str(d_name[offset]["baseSampleNum"])
                    txt4 = ""
                    T = d_name[offset]["rate"]/d_name[offset]["baseSampleNum"]
                    if T > 10000:
                        txt4 = "，且当前单个周期频率%.2fHz已经超过10000Hz" % (T)
                    elif T < 40:
                        txt4 = "，且当前单个周期频率%.2fHz已经低于40Hz" % (T)
                    g.Warning(txt1 + txt2 + txt3 + txt4, "音色：" + name)
            self.d_toneColour[name] = d_name

    def FileLoad(self, path):
        #只支持整形格式的wav文件
        waveFile = wave.open(path, 'rb')
        channels = waveFile.getnchannels()
        sampwidth = waveFile.getsampwidth()
        rate = waveFile.getframerate()
        signal = waveFile.readframes(-1)
        waveFile.rewind()
        samplePeak = sampwidth*8
        arr_baseWaveData = eval("np.frombuffer(signal, dtype = np.int" + str(samplePeak) + ")")
        waveFile.close()
        if channels == 2:
            #把双声道的双倍数据除以二简便运算
            arr_baseWaveData = arr_baseWaveData[::2]
        baseSampleNum = arr_baseWaveData.size
        d_output = {
            "arr_baseWaveData":arr_baseWaveData,
            "baseSampleNum":baseSampleNum,
            "sampwidth":sampwidth,
            "rate":rate,
            "samplePeak":samplePeak,
        }
        return d_output

    def CombineToMainData(self, arr_sound, combineTime):
        """
        startPoint:声音添加进主数据的时间点
        a1:主数据
        a2:待添加声音数据
        l1:a1的长度
        l2:a2的长度
        l3:a1与a2重合的长度
        """
        '''
        ################
        if startPoint < l1:
            if l3 < l2:
                a1 = np.concatenate((a1[:startPoint], a1[startPoint:] + a2[:l3], a3[l3:]))
            elif l3 == l2:
                if l1 == startPoint + l3:
                    a1 = np.concatenate((a1[:startPoint], a1[startPoint:] + a2))
                elif l1 > startPoint + l3:
                    a1 = np.concatenate((a1[:startPoint], a1[startPoint:startPoint + l3] + a2, a1[startPoint + l3:]))
            elif l3 == l1:
                a1 = np.concatenate((a1 + a2[:l1], a2[l1:]))
        elif startPoint == l1:
            a1 = np.concatenate((a1, a2))
        elif startPoint > l1:
            a1 = np.concatenate((a1, np.zeros((startPoint-l1)), a2))
        '''
        startPoint = int(combineTime * self.rate)
        l1 = self.arr_mainData.size
        l2 = arr_sound.size
        if l2 < l1-startPoint:
            l3 = l2
        else:
            l3 = l1-startPoint
        ###########
        if startPoint < l1:
            if l3 < l2:
                self.arr_mainData = np.concatenate((self.arr_mainData[:startPoint], self.arr_mainData[startPoint:] + arr_sound[:l3], arr_sound[l3:]))
            elif l3 == l2:
                if l1 == startPoint + l3:
                    self.arr_mainData = np.concatenate((self.arr_mainData[:startPoint], self.arr_mainData[startPoint:] + arr_sound))
                elif l1 > startPoint + l3:
                    self.arr_mainData = np.concatenate((self.arr_mainData[:startPoint], self.arr_mainData[startPoint:startPoint + l3] + arr_sound, self.arr_mainData[startPoint + l3:]))
            elif l3 == l1:
                self.arr_mainData = np.concatenate((self.arr_mainData + arr_sound[:l1], arr_sound[l1:]))
        elif startPoint == l1:
            self.arr_mainData = np.concatenate((self.arr_mainData, arr_sound))
        elif startPoint > l1:
            self.arr_mainData = np.concatenate((self.arr_mainData, np.zeros((startPoint-l1)), arr_sound))

    def CreateSound(self, musicScore):
        self.arr_mainData = np.array([])
        currentToneName = musicScore.pop(-1)
        self.d_preTone[currentToneName] = {}
        self.d_currentPreTone = self.d_preTone[currentToneName]
        self.d_currentToneColour = self.d_toneColour[currentToneName]
        num = len(musicScore)
        count = 0
        lastCount = 0
        progressBar.AddPart(text = "正在生成", totalNum = num)
        for l_line in musicScore:
            count += 1
            time = l_line[0]
            l_nowNoteData = l_line[1]
            for note in l_nowNoteData:
                try:
                    self.CombineToMainData(self.l_allSoundArr[self.RetrievalSound(note.Inentification())], time)
                except Exception as e:
                    g.indentationCount = 0
                    c.Say("\n行：" + str(note.line))
                    c.Say(note)
                    raise e
                progressBar.Update(count)
        progressBar.PopPart()
        return self.arr_mainData

    def RetrievalSound(self, d_settings):
        #生成标识
        s_identification = ""
        s_identification += str(d_settings["pitch"]) + " "
        s_identification += "%.2f" % d_settings["time"]
        s_identification += "%.2f" % d_settings["stress"]
        #s_identification += str(d_settings["staccato"] + d_settings["trill"]*2)#将两个布尔值合二为一
        #检索音
        if s_identification not in self.l_allSoundArr:
            self.l_allSoundArr[s_identification] = self.CreateDistinctiveSound(
                pitch = d_settings["pitch"],
                lastTime = d_settings["time"],
                stress = d_settings["stress"],
                line = d_settings["line"],
                #trill = d_settings["trill"],
                )
        return s_identification
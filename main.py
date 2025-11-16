import numpy as np
import wave
from pathlib import Path as CreatPath
from global_state import g
from cli import c
from parser import ParseInput
from synth import SoundCreate
from config import d_toneColour

class Main():
    def __init__(self, d_toneColour):
        self.parseInput = ParseInput()
        self.soundCreate = SoundCreate(d_toneColour)
        if g.d_temp != "":#开始运行
            d_temp = g.d_temp
            f = d_temp["fileName"]
            on = d_temp["outputName"]
            op = d_temp["outputPath"]
            l_order = d_temp["l_order"]
            try:
                self.GeneralAnalysis(fileName = f, outputName = on, outputPath = op, l_order = l_order)
            except BaseException as e:
                c.Say()
                g.UniversalPrint(text = "", end = "", mode = "0")
                raise e
            '''
                g.UniversalPrint(text = "", end = "", mode = "Error", restore = False)
                if str(e) != "":
                    print("Error:", str(e))
                g.UniversalPrint(text = "", end = "", mode = "0")
                sys.exit(0)
            '''

    def FileWrite(self, data, path):
        #wav格式全部采用最后一个乐谱对应的音色格式，可能会有问题！
        for offset in self.soundCreate.d_toneColour[self.nowToneColour]:
            d_nowToneColour = self.soundCreate.d_toneColour[self.nowToneColour][offset]
            break
        samplePeak = 2**(d_nowToneColour["samplePeak"]-2)
        maxSamplePeak = samplePeak-1
        minSamplePeak = -samplePeak+1
        #过值校正
        if data.max() > maxSamplePeak:
            data = data*maxSamplePeak/(data.max()-5)
        if data.min() < minSamplePeak:
            data = data*(-minSamplePeak)/(5-data.min())
        while np.where(data > maxSamplePeak)[0].size / d_nowToneColour["rate"] > 0.01:
            data = data* (10*maxSamplePeak / (max(data)+9*maxSamplePeak))
        while np.where(data < minSamplePeak)[0].size / d_nowToneColour["rate"] > 0.01:
            data = data* (10*minSamplePeak / (min(data)+9*minSamplePeak))
        data[np.where(data > maxSamplePeak)] = maxSamplePeak
        data[np.where(data < minSamplePeak)] = minSamplePeak
        #小声拉大
        maxSample = data.max()
        minSample = data.min()
        if maxSample < 0.95*samplePeak and -minSample < 0.95*samplePeak:
            #选出最大值和最小值中绝对值更大的
            bigger = maxSample if maxSample > -minSample else -minSample
            #将data整体拉大到最大音量
            data = data * (samplePeak/bigger)
        #规范data数组的格式
        data = eval("data.astype(np.int%d)" % d_nowToneColour["samplePeak"])
        #将数组的每一项扩大为两个相同的项，还原为简便运算而减少的数据
        data = np.repeat(data,2)
        #'''
        outFile = wave.open(path, 'wb')
        outFile.setnchannels(2)
        outFile.setsampwidth(d_nowToneColour["sampwidth"])
        outFile.setframerate(d_nowToneColour["rate"])
        outFile.writeframes(data.tobytes())
        outFile.close()
        #不要动这个井号，只动上面的'''

    def CreateArrData(self, file):
        #读，分析，生成，返回arr
        with open(file, "r", encoding = "utf-8") as f:
            music = f.read()
        g.indentationCount += 1
        c.Say("开始分析 '" + file + "'      ")
        g.indentationCount += 1
        l_music = self.parseInput.HandleOriginalMusicScore(music)
        g.indentationCount -= 1
        c.Say("'" + file + "' 分析完成", cleanUp = True)
        self.nowToneColour = l_music[-1]#！多个乐谱时强制规定了当前音色信息为最后一个乐谱的音色信息，可能会有问题，现在强制使用48000Hz采样率
        fileHash = g.GetSHA256(file)
        npyFileName = file[:-4] + "_" + fileHash + ".npy"
        g.indentationCount += 1
        if g.usePreFile and CreatPath(npyFileName).exists():
            c.Say("使用预处理文件")
            arr_music = np.load(npyFileName)
            g.indentationCount -= 1
        else:
            arr_music = self.soundCreate.CreateSound(l_music)
            g.indentationCount -= 1
            c.Say("'" + file + "' 生成完成", cleanUp = True)
            if g.savePreFile:
                g.indentationCount += 1
                c.Say("保存预处理文件")
                l_oldPreFile = list(CreatPath(file).parent.glob("*.npy"))
                if l_oldPreFile != []:
                    g.Warning("预处理文件有旧版，将自动覆盖", "预处理")
                    for path_file in l_oldPreFile:
                        if str(path_file).split("_")[0] == file[:-4]:
                            path_file.unlink()
                g.indentationCount -= 1
                np.save(npyFileName, arr_music)
        g.indentationCount -= 1
        return arr_music

    def CombineArrDatas(self, l_soundData, l_order = None):
        #若有l_order，len必须与len(l_soundData)相等，且全是数字，表示相对偏移秒数
        if l_order == None:
            l_order = [0 for i in range(len(l_soundData))]
        if len(l_order) != len(l_soundData):
            raise ValueError("数据数量与顺序数不同")
        try:
            l_order = [int(i) for i in l_order]
        except Exception as e:
            raise ValueError("顺序列表必须全是数字")
        #获取采样率
        for offset in self.soundCreate.d_toneColour[self.nowToneColour]:
            rate = self.soundCreate.d_toneColour[self.nowToneColour][offset]["rate"]
            break
        #负数回正
        if min(l_order) < 0:
            arr = np.array(l_order)
            arr = arr - arr.min()
        #有向后偏移就在前面补零
        for index in range(len(l_order)):
            if l_order[index] != 0:
                l_soundData[index] = np.concatenate((np.zeros((rate*l_order[index])), l_soundData[index]))
        maxLength = max([len(l_data) for l_data in l_soundData])
        arr = np.zeros((maxLength))
        for l_data in l_soundData:
            #在后边补零把长度补齐
            Dvalue = maxLength - len(l_data)
            if Dvalue > 0:
                l_data = np.concatenate((l_data, np.zeros((Dvalue))))
            #合并
            arr = arr + l_data
        return arr

    def MusicScore2WavFile(self, fileName, outputName = ""):
        from time import time as t
        _t = t()
        if outputName == "":
            self.FileWrite(self.CreateArrData(fileName + ".txt"), fileName + ".wav")
        else:
            self.FileWrite(self.CreateArrData(fileName + ".txt"), outputName + ".wav")
        g.indentationCount = 0
        c.Say( "'" + fileName.split("\\")[-1] + "' 处理完成 [%.2f s]\n" % (t() - _t) )

    def MusicScores2WavFile(self, l_files, outputName, l_order = None):
        from time import time as t
        _t = t()
        l_soundData = []
        for file in l_files:
            l_soundData.append(self.CreateArrData(file + ".txt"))
        arr_output = self.CombineArrDatas(l_soundData, l_order)
        self.FileWrite(arr_output, outputName + ".wav")
        g.indentationCount = 0
        c.Say( "'" + outputName.split("\\")[-1] + "'处理完成 [%.2f s]\n" % (t() - _t) )

    def RootScore2WavFile(self, file = "总谱.txt"):
        pass

    def GeneralAnalysis(self, fileName, outputName = "", outputPath = "", l_order = None):
        #输出目录检查
        if outputPath != "" and not CreatPath(outputPath).is_dir():
            raise OSError("输出目录" + outputPath + "不存在")
        #搜索文件
        l_matchedFiles = list(CreatPath(".").glob("**/*" + fileName + "*.txt"))
        if len(l_matchedFiles) > 1:#多个结果
            for i, name in enumerate(l_matchedFiles):
                c.Say(str(i+1) + ":\t" + str(name))
            c.Say("已找到多个匹配的文件，请输入你想分析的文件对应数字，若要分析多个文件并组合，用任意分隔符区分不同数字")
            g.UniversalPrint(fg = 11, mode = "", restore = False, end = "")
            l_need = list(input())
            g.UniversalPrint(mode = "", end = "")
            c.Say("-"*80)
            #解析输入中的数字
            needDel = []
            bAdd = 0
            for i in range(len(l_need)):
                if all([(i in g.l_numbers) for i in list(l_need[i])]):
                    if bAdd == 0:
                        count = 1
                        bAdd = 1
                        continue
                    else:
                        l_need[i-count] = l_need[i-count] + l_need[i]
                        count += 1
                else:
                    bAdd = 0
                needDel.append(i)
            for i in range(len(needDel)):
                l_need.pop(needDel[i]-i)
            if l_need == []:
                raise ValueError("输入不正确，取消分析")
            else:
                for i in range(len(l_need)):
                    l_need[i] = int(l_need[i])
                    if l_need[i] > len(l_matchedFiles):
                        raise ValueError("'" + str(l_need[i]) + "'超出了可选数字，取消分析")
            #生成路径
            l_matchedFiles = [CreatPath(l_matchedFiles[i-1]) for i in l_need]
            #分类处理
            if fileName == "总谱":
                if len(l_matchedFiles) == 1:
                    self.RootScore2WavFile(l_matchedFiles[0])
                else:
                    raise ValueError("总谱解析只支持单个总谱文件")
                return
            if len(l_need) == 1:#单个乐谱
                path_file = l_matchedFiles[0]
                #后转单文件分析处理
            else:#多个乐谱合并
                if outputPath == "":
                    baseParentPath = str(l_matchedFiles[0].parent)
                    b = True
                    for i in l_matchedFiles:
                        if str(i.parent) != baseParentPath:
                            b = False
                            break
                    if b:
                        g.Warning("未指定输出路径，默认为所有待分析乐谱所在目录'" + baseParentPath + "'", "路径未指定")
                        outputPath = baseParentPath
                    else:
                        g.Warning("未指定输出路径，默认为当前根目录", "路径未指定")
                if outputName == "":
                    outputName = fileName
                outputName = str(CreatPath(outputPath) / CreatPath(outputName))
                l_files = [str(path_file.parent) + "\\" + str(path_file.stem) for path_file in l_matchedFiles]
                self.MusicScores2WavFile(l_files, outputName, l_order)
                return
        elif len(l_matchedFiles) == 1:#单个结果
            path_file = CreatPath(l_matchedFiles[0])
            #后转单文件分析处理
        else:#无结果
            raise FileNotFoundError("找不到含" + fileName + "的文件")
        #单文件分析处理
        #生成输出位置
        if outputPath == "":
            if outputName != "":
                outputName = str(path_file.parent) + "\\" + outputName
        else:
            if outputName != "":
                outputName = str(CreatPath(outputPath) / CreatPath(outputName))
            else:
                outputName = str(CreatPath(outputPath) / CreatPath(str(path_file.stem)))
        #生成输入位置
        realFileName = str(path_file.parent) + "\\" + str(path_file.stem)
        self.MusicScore2WavFile(realFileName, outputName)

main = Main(d_toneColour)
main.GeneralAnalysis("教程")

c.main()

"""
main.MusicScores2WavFile(
    l_files = ["ep右手", "ep左手"],
    l_order = [0, 0],
    outputName = "ep",
    )
main.MusicScores2WavFile(
    l_files = ["飞向遥远的天空右", "飞向遥远的天空左"],
    l_order = [0, 0],
    outputName = "飞向遥远的天空",
    )
"""
'''
main.GeneralAnalysis("欢乐颂")
main.MusicScores2WavFile(
    l_files = ["飞向遥远的天空右", "飞向遥远的天空左"],
    l_order = [0, 0],
    outputName = "飞向遥远的天空",
    )
#'''

'''
d_temp = {
-12:"DO-",
-24:"DO--",
-36:"DO---",
24:"DO++",
12:"DO+",
0:"DO",
11:"XI",
9:"LA",
-5:"SO-",
-7:"FA-",
-8:"MI-",
-10:"RE-",
}
#'''

"""
=======================================
简略历程

1. 2.3.5.7.9
   4.4.8.4.4
   100行

2. 提出完备方案初步实现解码器：
    C4
    E4
    G4
   winsound

3. 解码器易用改进：
    C4
    E
    G
   #、b加入

   生成器重大突破：numpy实现

4. 解码器全面完善
   numpy成熟，高音生成成功，numpy加速100倍
   行破千

5. 两个类 => 四个类，重构
   提供接口
   main
   注释支持分割线

6. 解码器优化
   支持字符替换
   生成器低音提速50倍

7. 支持命令行模式
   main添加通用交互函数
   支持进度显示

8. 命令行改进
   优化进度显示改为进度条
   输出函数升级，多层管理，支持彩色
   支持预处理文件
   warning支持缩进

9. 输出函数重构
   进度条大幅优化
   生成器重大更新，钢琴模拟真实化
   改进连音逻辑
=======================================
"""
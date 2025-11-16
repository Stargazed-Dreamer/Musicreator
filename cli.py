import sys
from global_state import g

class CommandLine():
    def main(self):
        #所有输入，以空格切分成列表
        args = sys.argv
        #fileName, outputName = "", outputPath = "", l_order = None
        '''
        -q          quiet mode 不Warning
        -mmyR num   内存使用限制（MB）
        -mmyM num   内存限制模式（0 1 2）
        '''
        #
        '''
        d_correctOption = {
        "-i":"--inputFile",
        "-o":"--outputFile",
        "-t":"--testMode",
        "-h":"--help",
        "-p":"--outputPath",
        "-d":"--order",
        "-u":"--usePreFile",
        "-s":"--savePreFile",
        "-b":"--outputBaseFile",
        "-g":"--log",
        "-l":"--lyric",
        "-q":"--quiet",
        "-m":"--memoryUsageMode",
        "-r":"--memoryUsageRestriction",
        }
        l_allOption = d_correctOption.keys() + d_correctOption.values()
        #参数检查
        for i, v in enumerate(args):
            if (v[0] == "-") and (v not in d_correctOption.values()):
                if v not in d_correctOption.keys():
                    self.RaiseError("未知参数 " + str(v))
                else:
                    args[i] = d_correctOption[v]
        #参数对应切分
        d_currentOption = {}
        for arg in sys.argv:
            if arg in d_correctOption:
                l_nowContent = []
                d_currentOption[arg] = l_nowContent
            else:
                try:
                    l_nowContent.append(arg)
                except NameError:
                    self.RaiseError("'%s'是一个不属于任何一个参数的值" % str(arg))
        #============================!!!！！！！！xia下面得改
        '''
        #
        #
        #====================================================
        d_correctOption = {
        "-f":1,
        "-oname":1,
        "-opath":1,
        "-order":2**30,
        "-usepf":0,
        "-savepf":0,
        "-h":0
        }
        #参数转换
        for i, v in enumerate(args):
            if v[0] == "-" or v[0] == "/":
                args[i] = v.lower().replace("/", "-")
                if args[i] not in d_correctOption:
                    self.RaiseError("未知参数 " + str(args[i]))
        #参数对应切分
        d_currentOption = {}
        l_nowContent = []
        for arg in sys.argv:
            if arg in d_correctOption:
                l_nowContent = []
                d_currentOption[arg] = l_nowContent
            else:
                l_nowContent.append(arg)
        #====================================================
        #参数数量检查
        #先排除结尾的order
        if "-order" in d_currentOption:
            l_order = d_currentOption.pop("-order")
        else:
            l_order = None
        for i in d_currentOption:
            if len(d_currentOption[i]) != d_correctOption[i]:
                self.RaiseError("参数'" + str(i) + "'的值过多或缺失")
        #帮助
        if "-h" in d_currentOption or d_currentOption == {}:
            self.LayoutHelp()
        #赋值
        if "-f" not in d_currentOption:
            self.RaiseError("'-f'是必须传入的参数")
        f = d_currentOption["-f"][0]
        if "-oname" in d_currentOption:
            on = d_currentOption["-oname"][0]
        else:
            on = ""
        if "-opath" in d_currentOption:
            op = d_currentOption["-opath"][0]
        else:
            op = ""
        if "-usepf" in d_currentOption:
            g.usePreFile = True
        if "-savepf" in d_currentOption:
            g.savePreFile = True
        g.d_temp = {"fileName":f,
                    "outputName":on,
                    "outputPath":op,
                    "l_order":l_order,
                    }
        
    def LayoutHelp(self):
        #sys.argv[0] 是键入的文件名
        help_content = '''
        音乐分析 v1.2
    
        Usage: python {} -f fileName [-oPath outputPath] [-oName outputName] [-usePF] [-savePF] [-order o1, o2, o3, ……]
    
        -f      : file name    文件名（不包括后缀）
        -oName  : output name  输出文件名（不包括后缀）
        -oPath  : output path  输出路径
        -usePF  : use prefile  使用预处理文件
        -savePF : save prefile 保存预处理文件
        -order  : 多个文件的顺序，参数个数应与文件数相同

        -也可替换为/，参数名不区分大小写

        示例: python {} -f 乐谱名 -usePF -savePF
        '''.format(sys.argv[0], sys.argv[0])
        self.Say(help_content)
        sys.exit(0)
    
    def RaiseError(self, text):
        text += "\n想要查看帮助，请输入 'python {} -h'".format(sys.argv[0])
        self.Say(text)
        sys.exit(0)     

    def Say(self, text = "", end = "\n", useIndent = True, cleanUp = False):
        if cleanUp:
            t1 = "\r" + " "*75 + "\r"
        else:
            t1 = ""
        if useIndent:
            t2 = g.indentationCount*"    "
        else:
            t2 = ""
        t3 = str(text)
        text = t1 + t2 + t3
        g.UniversalPrint(text, end = end)

c = CommandLine()
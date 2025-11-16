from global_state import g

class MusicalNote():
    def __init__(self, pitchName = "C", line = 0, silentEnd = 0.01):
        self.pitchName = pitchName
        self.line = line
        self.pitch = g.d_pitchTable[pitchName]
        self.silentEnd = silentEnd
        self.time = 0
        self.stress = 1
        self.tiesTime = 0
        #self.trill = False

    def __str__(self):
        return str(self.TestContent())

    def Set(self, d_settings):
        self.silentEnd = d_settings["silentEnd"]
        self.time += d_settings["time"]
        if "tiesTime" in d_settings:
            self.tiesTime = d_settings["tiesTime"]
        if "stress" in d_settings:
            self.stress = d_settings["stress"]

    def SimpleContent(self):
        d_output = {
        "silentEnd":self.silentEnd,
        "time":self.time,
        }
        return d_output

    def Content(self):
        d_output = {
        "silentEnd":self.silentEnd,
        "time":self.time,
        "stress":self.stress,
        "tiesTime":self.tiesTime,
        }
        return d_output

    def Inentification(self):
        if self.time > 0.1:
            time = self.time-self.silentEnd
        else:
            time = self.time
        d_output = {
        "pitch":self.pitch,
        "time":time+self.tiesTime,
        "stress":self.stress,
        "line":self.line
        #"trill":self.trill,
        }
        return d_output

    def TestContent(self):
        return {
        "pitchName":self.pitchName,
        "pitch":self.pitch,
        "time":self.time,
        "silentEnd":self.silentEnd,
        "stress":self.stress,
        "line":self.line,
        "tiesTime":self.tiesTime,
        #"trill":self.trill,
        }
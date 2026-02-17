import screen
import keyboard
import time
import sdcard
import machine
import os
import json
import math
import sys
import io
import esp32
import network
import socket
from speaker import Audio

kb = keyboard.KeyBoard()
scr = screen.Screen()
backButton = machine.Pin(0, machine.Pin.IN)
audio = Audio()

wifiActive = False
wifiConnected = False
wifiInMenu = False
wifi = network.WLAN(network.STA_IF)
def wifiOn():
    wifi.active(True)
    wifiActive = True
def wifiOff():
    if wifiConnected:
        wifiDisconnect()
    wifi.active(False)
    wifiActive = False
def wifiConnect(ssid, password):
    wifi.connect(ssid, password)
    wifiConnected = True
def wifiDisconect():
    wifi.disconnect()
    wifiConnected = False
def wifiIsConnected():
    return wifi.isconnected()
def wifiScan():
    return wifi.scan()
def wifiSettings():
    while True:
        if wifiActive:
            if wifiIsConnected():
                status = "Connected"
            elif wifiConnected:
                status = "Connecting"
        else:
            status = "Off"
        s = selectItem(f"WiFi {status}", ["Exit"])
        if s == 0:
            break


def getKey():
    while kb.get_pressed_keys():
        pass
    while not kb.get_pressed_keys():
        pass
    return kb.get_pressed_keys()[0]


scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
scr.txt("Welcome to", 0, 0, 255, 255, 255, 0, 0, 0)
scr.txt("CardOS 2.", 0, 32, 255, 255, 255, 0, 0, 0)
scr.txt("Press o to", 0, 64, 255, 255, 255, 0, 0, 0)
scr.txt("continue.", 0, 96, 255, 255, 255, 0, 0, 0)

while getKey() != "o":
    pass

scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)

while True:
    try:
        sd = sdcard.SDCard(machine.SoftSPI(sck=40, miso=39, mosi=14), machine.Pin(12))
        vfs = os.VfsFat(sd)
        break
    except OSError:
        scr.txt("Waiting for SD", 0, 0, 255, 255, 255, 0, 0, 0)
        scr.txt("card...", 0, 32, 255, 255, 255, 0, 0, 0)
        time.sleep(1)


def doMountCard():
    os.mount(vfs, "/sd")


def doUmountCard():
    os.umount("/sd")


def mountCard():
    if safeMode:
        doMountCard()


def umountCard():
    if safeMode:
        doUmountCard()


def isFile(fn):
    try:
        with open(fn, "rb") as f:
            pass
        return True
    except:
        return False


def delInFolder(f2):
    if f2.endswith("/"):
        f = f2 + ""
    else:
        f = f2 + "/"
    try:
        listed = os.listdir(f[:-1])
        if len(listed) > 0:
            files = [f + x for x in listed]
            for file in files:
                if isFile(file):
                    os.remove(file)
                else:
                    delInFolder(file)
                    os.rmdir(file)
    except OSError:
        pass


def yesNoBox(prompt, default):
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt(prompt[0], 0, 0, 255, 255, 255, 0, 0, 0)
    scr.txt(prompt[1], 0, 32, 255, 255, 255, 0, 0, 0)
    scr.txt(prompt[2], 0, 64, 255, 255, 255, 0, 0, 0)
    scr.txt("  Yes    No    ", 0, 96, 255, 255, 255, 0, 0, 0)
    choice = not not default
    while True:
        scr.rect(0, 128, 240, 1, 0, 0, 0)
        scr.rect(32+(0 if choice else 104), 128, 48, 1, 255, 255, 255)
        k = getKey()
        if k == "ENT":
            return choice
        elif k in [",", "/"]:
            choice = not choice


doMountCard()
try:
    with open("/sd/preferences.txt", "rt") as f:
        json.loads(f.read())
except:
    if yesNoBox(["Card corrupted", "or not set up.", "Erase and fix?"], False):
        scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
        scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
        delInFolder("/sd")
        os.mkdir("/sd/programs")
        os.mkdir("/sd/modules")
        os.mkdir("/sd/user files")
        with open("/sd/preferences.txt", "wt") as f:
            f.write("{}")
        with open("/sd/background programs.json", "wt") as f:
            f.write("[]")
        scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
        scr.txt("Done. Please", 0, 0, 255, 255, 255, 0, 0, 0)
        scr.txt("reboot now.", 0, 32, 255, 255, 255, 0, 0, 0)
doUmountCard()

def timedSleepMode(secs, doDisplayOff=True):
    stopBGTimer()
    esp32.wake_on_ext0(pin=backButton, level=esp32.WAKEUP_ALL_LOW)
    if doDisplayOff:
        scr.tft.sleep_mode(True)
    machine.lightsleep(secs * 1000)
    if doDisplayOff:
        scr.tft.sleep_mode(False)
    startBGTimer()


def untimedSleepMode(doDisplayOff=True):
    stopBGTimer()
    esp32.wake_on_ext0(pin=backButton, level=esp32.WAKEUP_ALL_LOW)
    if doDisplayOff:
        scr.tft.sleep_mode(True)
    machine.lightsleep()
    if doDisplayOff:
        scr.tft.sleep_mode(False)
    startBGTimer()


def periodicSleepMode(periodsecs, periodic, doDisplayOff=True):
    stopBGTimer()
    if doDisplayOff:
        scr.tft.sleep_mode(True)
    while True:
        timedSleepMode(periodsecs, doDisplayOff=False)
        if not backButton.value(): # button was pressed
            break
        else:
            periodic()
    if doDisplayOff:
        scr.tft.sleep_mode(False)
        scr.reinit()
    startBGTimer()


def timedPeriodicSleepMode(length, periodsecs, periodic, doDisplayOff=True):
    stopBGTimer()
    if doDisplayOff:
        scr.tft.sleep_mode(True)
    for i in range(int(length/periodsecs)):
        timedSleepMode(periodsecs, doDisplayOff=False)
        if not backButton.value(): # button was pressed
            break
        else:
            periodic()
    if doDisplayOff:
        scr.tft.sleep_mode(False)
        scr.reinit()
    startBGTimer()


def selectItem(title, options, sleepMode="", period=0, wakeFunction=None):
    pageCount = math.ceil(len(options)/3)
    oldSelected = 0
    selected = 0
    oldPage = -1
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt(title, 0, 0, 255, 255, 255, 0, 0, 0)
    while True:
        page = selected // 3
        if page != oldPage:
            oldPage = page + 0
            scr.fillRect(0, 32, scr.width, scr.height - 32, 0, 0, 0)
            try:
                scr.txt(options[page*3], 16, 32, 255, 255, 255, 0, 0, 0)
                scr.txt(options[page*3+1], 16, 64, 255, 255, 255, 0, 0, 0)
                scr.txt(options[page*3+2], 16, 96, 255, 255, 255, 0, 0, 0)
            except IndexError:
                pass
            scr.txt(str(page), 16 * (15-len(str(page))), 0, 255, 255, 255, 0, 0, 0)
        scr.txt(" ", 0, 32*(oldSelected % 3 + 1), 255, 255, 255, 0, 0, 0)
        scr.txt(">", 0, 32*(selected % 3 + 1), 255, 255, 255, 0, 0, 0)
        oldSelected = selected + 0
        key = getKey()
        if key == ".":
            selected += 1
        elif key == ";":
            selected -= 1
        elif key == ",":
            selected -= 3
            if selected < 0:
                selected = 0
        elif key == "/":
            selected += 3
            if selected > len(options) - 1:
                selected = len(options) - 1
        elif key == "ENT":
            return selected
        elif key == "s":
            if type(sleepMode) == type(0):
                timedSleepMode(sleepMode)
            elif sleepMode == "untimed":
                untimedSleepMode()
            elif sleepMode == "periodic":
                periodicSleepMode(period, wakeFunction)
        if selected < 0:
            selected = len(options) - 1
        elif selected > len(options) - 1:
            selected = 0


def editLine(title, text1):
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt(title, 0, 0, 255, 255, 255, 0, 0, 0)
    text = text1 + ""
    cursor = 0
    layer = ""
    while True:
        if cursor < 6:
            scr.fillRect(0, 32, scr.width, scr.height - 32, 0, 0, 0)
            scr.txt(text, 0, 32, 255, 255, 255, 0, 0, 0)
            scr.fillRect(16 * cursor, 64, 16, 4, 255, 255, 255)
        else:
            scr.fillRect(0, 32, scr.width, scr.height - 32, 0, 0, 0)
            scr.txt(text[cursor-6:min([len(text), cursor+9])], 0, 32, 255, 255, 255, 0, 0, 0)
            scr.fillRect(16 * 6, 64, 16, 4, 255, 255, 255)
        if layer != "":
            scr.txt(layer, 0, 96, 255, 255, 255, 0, 0, 0)
        key = getKey()
        if len(key) == 1 and layer != "FN":
            character = key + ""
            if layer == "SHIFT":
                character = keyboard.shifted(key)
            text = text[:cursor] + character + text[cursor:]
            cursor += 1
        elif key in ["SHIFT", "FN"]:
            if key == layer:
                layer = ""
            else:
                layer = key + ""
        elif key == "SPC":
            text = text[:cursor] + " " + text[cursor:]
            cursor += 1
        elif key == "BSPC":
            text = text[:cursor-1] + text[cursor:]
            cursor -= 1
        elif key == ",":
            cursor -= 1
        elif key == "/":
            cursor += 1
        elif key == "ENT" or key == "`":
            return text
        if cursor > len(text):
            cursor = 0
        elif cursor < 0:
            cursor = len(text) + 0


def dialogueBox(message):
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    try:
        scr.txt(message[:15], 0, 0, 255, 255, 255, 0, 0, 0)
        scr.txt(message[15:30], 0, 32, 255, 255, 255, 0, 0, 0)
        scr.txt(message[30:], 0, 64, 255, 255, 255, 0, 0, 0)
    except IndexError:
        pass
    scr.txt("OK", 16 * 6 + 8, 96, 255, 255, 255, 0, 0, 0)
    scr.fillRect(16 * 6 + 8, 128, 32, 4, 255, 255, 255)
    while getKey() != "ENT":
        pass


def listDialogueBox(message, text="OK"):
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    try:
        scr.txt(message[0], 0, 0, 255, 255, 255, 0, 0, 0)
        scr.txt(message[1], 0, 32, 255, 255, 255, 0, 0, 0)
        scr.txt(message[2], 0, 64, 255, 255, 255, 0, 0, 0)
    except IndexError:
        pass
    scr.txt(text, int((scr.width-len(text)*16)/2), 96, 255, 255, 255, 0, 0, 0)
    scr.fillRect(int((scr.width-len(text)*16)/2), 128, len(text)*16, 4, 255, 255, 255)
    while getKey() != "ENT":
        pass


def programEditor(program):
    while True:
        scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
        scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
        mountCard()
        fileNames = os.listdir("/sd/programs/" + program)
        umountCard()
        choice = selectItem(program, ["Exit", "Create file", "Edit file", "Delete file" ]) #, "Test Program"])
        if choice == 0:
            return
        elif choice == 1:
            # Create file
            fileName = editLine("File name?", "").replace("/", "").strip()[:14]
            scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
            scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
            mountCard()
            status = ""
            if fileName in fileNames:
                status = "file exists"
            else:
                with open("/sd/programs/" + program + "/" + fileName, "wt") as f:
                    f.write("")
            umountCard()
            if status == "file exists":
                dialogueBox("That file      already exists.")
            else:
                dialogueBox("That file was  created.")
        elif choice == 2:
            # Edit file
            choice = selectItem("File to edit?", ["Cancel"] + fileNames)
            if choice == 0:
                # cancel was chosen
                listDialogueBox(["The operation", "was cancelled."])
            else:
                fileName = fileNames[choice - 1]
                mountCard()
                with open("/sd/programs/" + program + "/" + fileName, "rt") as f:
                    content = f.read()
                umountCard()
                newContent = editText(fileName, content)
                if yesNoBox(["Keep changes?", "", ""], True):
                    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
                    scr.txt("Saving", 0, 0, 255, 255, 255, 0, 0, 0)
                    scr.txt("changes...", 0, 32, 255, 255, 255, 0, 0, 0)
                    mountCard()
                    with open("/sd/programs/" + program + "/" + fileName, "wt") as f:
                        f.write(newContent)
                    umountCard()
                else:
                    listDialogueBox(["The operation", "was cancelled."])
        elif choice == 3:
            # Delete file
            deleteOptions = [x for x in fileNames]
            deleteOptions.remove("main.py")
            deleteChoice = selectItem("File to delete?", ["Cancel"] + deleteOptions)
            if deleteChoice == 0:
                dialogueBox("The operation  was cancelled.")
            else:
                fileName = deleteOptions[deleteChoice - 1]
                if yesNoBox(["Delete this", "file?", ""], False):
                    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
                    scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
                    fileName = fileNames[deleteChoice - 1]
                    mountCard()
                    os.remove("/sd/programs/" + program + "/" + fileName)
                    umountCard()
                    dialogueBox("The file was   deleted.")
                else:
                    dialogueBox("The operation  was cancelled.")
        elif choice == 4:
            # Test program
            dialogueBox("This feature   isn't ready    yet.")


def editText(title, txt1):
    txt = txt1 + ""
    cursor = 0
    layer = ""
    while True:
        toCursor = txt[:cursor]
        lineNumber = toCursor.count("\n")
        if "\n" in toCursor:
            cursorX = len(toCursor) - toCursor.rfind("\n")
        else:
            cursorX = len(toCursor)
        if cursorX < 6:
            viewportX = 0
        else:
            viewportX = cursorX - 6
        if lineNumber < 1:
            viewportY = 0
        else:
            viewportY = lineNumber - 1
        try:
            lines = []
            lines.append(txt.split("\n")[viewportY])
            lines.append(txt.split("\n")[viewportY + 1])
            lines.append(txt.split("\n")[viewportY + 2])
        except IndexError:
            pass
        scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
        scr.txt(title, 0, 0, 255, 255, 255, 0, 0, 0)
        scr.txt({"": "", "FN": "F", "SHIFT": "^"}[layer], scr.width - 16, 0, 255, 255, 255, 0, 0, 0)
        try:
            scr.txt(lines[0][viewportX:min([viewportX+15, len(lines[0])])], 0, 32, 255, 255, 255, 0, 0, 0)
            scr.txt(lines[1][viewportX:min([viewportX+15, len(lines[1])])], 0, 64, 255, 255, 255, 0, 0, 0)
            scr.txt(lines[2][viewportX:min([viewportX+15, len(lines[2])])], 0, 96, 255, 255, 255, 0, 0, 0)
        except IndexError:
            pass
        scr.fillRect(16 * (cursorX - viewportX) - (16 if lineNumber > 0 else 0), 32 * ((lineNumber-viewportY) + 1), 2, 32, 255, 255, 255)
        k = getKey()
        if k in ["FN", "SHIFT"]:
            if k == layer:
                layer = ""
            else:
                layer = k + ""
        elif layer == "FN":
            if k == "`": # this is escape in the function layer
                return txt
            elif k == ",": # left
                cursor -= 1
            elif k == "/": # right
                cursor += 1
            elif k == ";": # up
                cursor -= len(txt.split("\n")[lineNumber - 1 % (txt.count("\n") + 1)]) + 1
            elif k == ".": # down
                cursor += len(txt.split("\n")[lineNumber]) + 1
            elif k == "BSPC":
                txt = txt[:cursor-1] + txt[cursor:]
                cursor -= 1
        elif len(k) == 1:
            if layer == "":
                txt = txt[:cursor] + k + txt[cursor:]
            elif layer == "SHIFT":
                txt = txt[:cursor] + keyboard.shifted(k) + txt[cursor:]
            cursor += 1
        elif k == "BSPC":
            txt = txt[:cursor-1] + txt[cursor:]
            cursor -= 1
        elif k == "ENT":
            txt = txt[:cursor] + "\n" + txt[cursor:]
            cursor += 1
        elif k == "SPC":
            txt = txt[:cursor] + " " + txt[cursor:]
            cursor += 1
        if cursor < 0:
            cursor = len(txt)
        elif cursor > len(txt):
            cursor = 0


safeMode = selectItem("Choose mode?", ["longevity", "low data loss"]) == 1
if not safeMode:
    listDialogueBox(["Because you are", "in longevity", "mode,"], text="continue")
    listDialogueBox(["You must shut", "down the device", "in the options"], text="continue")
    listDialogueBox(["menu before", "you turn it", "off."], text="OK")
else:
    listDialogueBox(["Low data loss", "mode reduces", "the chance of"], text="continue")
    listDialogueBox(["data loss, but", "can make the", "card"], text="continue")
    listDialogueBox(["wear out", "faster."], text="OK")


scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)


docs = """\
Background programs:
  def function(awakeMode):
    pass
  bgps.append(BGP(self, function, period))
  cardosbg.signalsRecieved[index] = (from, data)
  cardosbg.sendSignalToActiveProgram(self, data)
  cardosbg.sendSignal(self, to, data)
  cardosbg.getActiveProgram(self)

loadFile(self, filename)
txt(self, txt, x, y, fr, fg, fb, br, bg, bb)
clear(self)
size(self)
rect(self, x, y, w, h, r, g, b)
getKey(self)
getKeys(self)
editText(self, title, txt)
editLine(self, title, txt)
yesNoBox(self, prompt, default)
selectItem(self, title, options)
listDialogueBox(self, message, text="OK")
pg(self, points, x, y, r, g, b)
line(self, x1, y1, x2, y2, r, g, b)
hline(self, x, y, w, r, g, b)
vline(self, x, y, h, r, g, b)
BGOverride(self, value)
def getSignals(self):
sendSignal(self, to, data):
sleep(self):
timedSleep(self, length, period=backgroundPeriodSlow, onWake=onPeriodicWake):
playTone(self, freq, vol, length):
playSample(self, sample):
runOSCode(self, code):"""

'sleepMode="periodic", period=backgroundPeriodSlow, wakeFunction=onPeriodicWake'
backgroundProcesses = []
def onPeriodicWake():
    for backgroundProcess in backgroundProcesses:
        backgroundProcess.update(backgroundPeriodSlow, False)


programRunning = None
backgroundOverride = False
def onBackgroundTick(timer):
    if (not programRunning) or backgroundOverride:
        for backgroundProcess in backgroundProcesses:
            backgroundProcess.update(backgroundPeriodFast, True)


backgroundPeriodFast = 30
backgroundPeriodSlow = 60
backgroundTimer = machine.Timer(1)

def startBGTimer():
    backgroundTimer.init(mode=machine.Timer.PERIODIC, period=backgroundPeriodFast * 1000, callback=onBackgroundTick)


def stopBGTimer():
    backgroundTimer.deinit()


def getError(e):
    buffer = io.StringIO()
    sys.print_exception(e, buffer)
    error = buffer.getvalue()
    return error


class BackgroundProcess:
    def __init__(self, function, period):
        self.function = function
        self.period = period
        self.timer = 0
    def update(self, timePassed, awakeMode):
        self.timer += timePassed
        if self.timer >= period:
            self.timer = 0
            try:
                self.function(awake)
            except:
                pass


signalMethods = {}
activePRGSignals = []
class API:
    def __init__(self, filepath):
        self.filepath = filepath
        self.midc = audio.midc + 0	
    def loadFile(self, filename):
        if filename[0] != "/":
            loadpath = "/".join(self.filepath.split("/")[:-1]) + "/" + filename
        else:
            loadpath = filename + ""
        namespace = {"cardos": API(loadpath)}
        with open(loadpath, "rt") as f:
            content = f.read()
        exec(content, namespace)
        return namespace
    def txt(self, txt, x, y, fr, fg, fb, br, bg, bb):
        scr.txt(txt, x, y, fr, fg, fb, br, bg, bb)
    def clear(self):
        scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    def size(self):
        return (scr.width, scr.height)
    def rect(self, x2, y2, w2, h2, r, g, b):
        x = x2 + 0
        y = y2 + 0
        w = w2 + 0
        h = h2 + 0
        if w2 < 0:
            x = x2 - w2
            w = 0 - w2
        if h2 < 0:
            y = y2 - h2
            h = 0 - h2
        scr.fillRect(x, y, w, h, r, g, b)
    def getKey(self):
        return getKey()
    def getKeys(self):
        return kb.get_pressed_keys()
    def editText(self, title, txt):
        return editText(title, txt)
    def editLine(self, title, txt):
        return editLine(title, txt)
    def yesNoBox(self, prompt, default):
        return yesNoBox(prompt, default)
    def selectItem(self, title, options, canSleep=False):
        if canSleep:
            return selectItem(title, options, sleepMode="periodic", period=backgroundPeriodSlow, wakeFunction=onPeriodicWake)
        else:
            return selectItem(title, options)
    def listDialogueBox(self, message, text="OK"):
        listDialogueBox(message, text)
    def pg(self, points, x, y, r, g, b):
        scr.pg(points, x, y, r, g, b)
    def line(self, x1, y1, x2, y2, r, g, b):
        scr.line(x1, y1, x2, y2, r, g, b)
    def hline(self, x, y, w, r, g, b):
        scr.hline(x, y, w, r, g, b)
    def vline(self, x, y, h, r, g, b):
        scr.hline(x, y, h, r, g, b)
    def BGOverride(self, value):
        backgroundOverride = not not value
    def getSignals(self):
        return activePRGSignals
    def sendSignal(self, to, data):
        BGAPIs[to].signalsRecieved.append((programRunning, data))
    def sleep(self):
        periodicSleepMode(backgroundPeriodSlow, onPeriodicWake)
    def timedBasicSleep(self, length):
        timedSleepMode(length)
    def playTone(self, freq, vol, length):
        audio.playTone(freq, vol, length)
    def playSample(self, sample):
        audio.playSample(sample)
    def runOSCode(self, code):
        exec(code)


BGAPIs = {}
class BGAPI:
    def __init__(self, file):
        self.file = file
        self.signalsRecieved = []
    def sendSignalToActiveProgram(self, data):
        activePRGSignals.append((self.file, data))
    def sendSignal(self, to, data):
        try:
            BGAPIs[to].signalsRecieved.append((self.file, data))
        except Exception as e:
            errorLog += bgfile + "\n" + getError(e) + "\n\n"
    def getActiveProgram(self):
        return programRunning


if not safeMode:
    doMountCard()


errorLog = ""

mountCard()
try:
    with open("/sd/background programs.json", "rt") as f:
        bgfiles = json.loads(f.read())
except ValueError:
    with open("/sd/background programs.json", "wt") as f:
        f.write("[]")
        bgfiles = []
for bgfile in bgfiles:
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt("Loading BG...", 0, 0, 255, 255, 255, 0, 0, 0)
    scr.txt(bgfile[:15], 0, 0, 255, 255, 255, 0, 0, 0)
    scr.txt(bgfile[15:30], 0, 0, 255, 255, 255, 0, 0, 0)
    if len(bgfile) > 45:
        scr.txt(bgfile[30:42] + "...", 0, 0, 255, 255, 255, 0, 0, 0)
    else:
        scr.txt(bgfile[30:], 0, 0, 255, 255, 255, 0, 0, 0)
    try:
        with open(bgfile, "rt") as f:
            code = f.read()
        api = BGAPI(bgfile)
        exec(code, {"bgps": backgroundProcesses, "BGP": BackgroundProcess, "cardosbg": api})
        BGAPIs[bgfile] = api
        "function(awakeMode), period"
    except Exception as e:
        errorLog += bgfile + "\n" + getError(e) + "\n\n"
umountCard()

def shutdown():
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt("Shutting down", 0, 0, 255, 255, 255, 0, 0, 0)
    scr.txt("...", 0, 32, 255, 255, 255, 0, 0, 0)
    stopBGTimer()
    if not safeMode:
        doUmountCard()
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)


startBGTimer()

while True:
    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
    scr.txt("Loading Menu...", 0, 0, 255, 255, 255, 0, 0, 0)
    mountCard()
    programs = os.listdir("/sd/programs")
    umountCard()
    choice = selectItem("Menu", ["Options"] + programs, sleepMode="periodic", period=backgroundPeriodSlow, wakeFunction=onPeriodicWake)
    if choice == 0:
        # options menu
        option = selectItem("Options", ["Back to menu", "Create Program", "Edit Program", "Delete Program", "Reboot", "Shut down", "Documentation", "BGPrograms", "Error Log", "Recieve File", "WiFi Settings"], sleepMode="periodic", period=backgroundPeriodSlow, wakeFunction=onPeriodicWake)
        if option == 0:
            pass
        elif option == 1:
            # Create Program
            name = editLine("Program name?", "").replace("/", "").replace(".", "").strip()[:14]
            if name in programs:
                dialogueBox("That name is   already used.")
            elif name == "":
                listDialogueBox(["Do not use an", "empty name."])
            else:
                scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
                scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
                mountCard()
                os.mkdir("/sd/programs/" + name)
                with open("/sd/programs/" + name + "/main.py", "wt") as f:
                    f.write("")
                umountCard()
        elif option == 2:
            # Edit Program
            editChoice = selectItem("Program name?", ["Cancel"] + programs)
            if editChoice == 0:
                dialogueBox("Operation      cancelled.")
            else:
                programEditor(programs[editChoice - 1])
        elif option == 3:
            # Delete Program
            deleteChoice = selectItem("Program name?", ["Cancel"] + programs)
            if deleteChoice == 0:
                pass
            else:
                toDelete = programs[deleteChoice - 1]
                if yesNoBox(["Delete", toDelete, "?"], False):
                    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
                    scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
                    mountCard()
                    delInFolder("/sd/programs/" + toDelete)
                    os.rmdir("/sd/programs/" + toDelete)
                    umountCard()
                else:
                    dialogueBox("The program wasnot deleted.")
        elif option == 4:
            shutdown()
            sys.exit()
        elif option == 5:
            shutdown()
            while True:
                pass
        elif option == 6:
            editText("Documentation", docs)
        elif option == 7: # background programs
            mountCard()
            with open("/sd/background programs.json", "rt") as f:
                content = f.read()
            umountCard()
            content2 = editText("BGPrograms", content)
            try:
                r = json.loads(content2)
                if type(r) != type([]):
                    1/0
                for x in r:
                    if type(x) != type(""):
                        1/0
                del r
                if yesNoBox(["Save changes?", "", ""], True):
                    scr.fillRect(0, 0, scr.width, scr.height, 0, 0, 0)
                    scr.txt("Loading...", 0, 0, 255, 255, 255, 0, 0, 0)
                    mountCard()
                    with open("/sd/background programs.json", "wt") as f:
                        f.write(content2)
                    umountCard()
                    listDialogueBox(["You must reboot", "in order to load the changes"])
            except:
                listDialogueBox(["Invalid", "configuration-", "try again."])
        elif option == 8: # error log
            editText("Error Log", errorLog)
        elif option == 9: # recieve file
            if yesNoBox(["Are you sure?","",""], False):
                if not safeMode:
                    doUmountCard()
                path = input("Path:")
                data = json.loads(input("json data:"))
                if not safeMode:
                    doMountCard()
                if yesNoBox(["Continue the","operation?",""],True):
                    try:
                        with open(path, wt) as f:
                            f.write(data)
                    except:
                        listDialogueBox(["An error has","occured.","Rebooting..."],"Reboot")
                        if not safeMode:
                            doUmountCard()
        elif option == 10: # WiFi settings
            wifiSettings()
    else:
        program = programs[choice - 1]
        mountCard()
        with open("/sd/programs/" + program + "/main.py", "rt") as f:
            content = f.read()
        error = ""
        programRunning = "/sd/programs/" + program
        activePRGSignals = []
        try:
            exec(content, {"cardos": API("/sd/programs/" + program + "/main.py")})
        except Exception as e:
            buffer = io.StringIO()
            sys.print_exception(e, buffer)
            error = buffer.getvalue()
        umountCard()
        programRunning = None
        backgroundOverride = False
        if error:
            editText("Error", error)






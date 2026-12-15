#!/usr/bin/env python3
"""Bounded offline gate acceptance, never claims live activation or playback."""
import subprocess, time, re, json, xml.etree.ElementTree as ET
PKG="tv.cap.player.alaa"
ACT=PKG+"/com.alaa.capplayer.panel.PanelGateActivity"
checks=[]
def adb(*args,ok=True):
    result=subprocess.run(["adb",*args],capture_output=True,text=True,timeout=40)
    if ok and result.returncode: raise RuntimeError("ADB command failed: "+result.stderr[-1200:])
    return result.stdout+result.stderr
def check(name,condition):
    if not condition: raise AssertionError(name)
    checks.append(name); print("PASS "+name,flush=True)
def hierarchy():
    adb("shell","uiautomator","dump","/sdcard/qa-window.xml")
    text=adb("exec-out","cat","/sdcard/qa-window.xml")
    return ET.fromstring(text[text.index("<?xml"):])
def launch():
    result=adb("shell","am","start","-W","-n",ACT)
    check("launcher activity starts","Status: ok" in result)
    end=time.monotonic()+30
    while time.monotonic()<end:
        root=hierarchy()
        labels=[node.get("text","") for node in root.iter("node")]
        code=next((s for s in labels if re.fullmatch("[A-F0-9]{12}",s)),None)
        if code: return code,labels
        time.sleep(1)
    raise AssertionError("Keystore-backed identity not visible on gate")
print(adb("shell","getprop","ro.build.version.sdk").strip())
result=adb("install","-r","/tmp/qa.apk")
check("separate package installs","Success" in result)
adb("logcat","-c")
first,labels=launch()
check("identity format is correct",bool(re.fullmatch("[A-F0-9]{12}",first)))
check("offline configuration stays at gate","PanelGateActivity" in adb("shell","dumpsys","activity","activities"))
check("verification action is available",any("التحقق" in label for label in labels))
adb("shell","am","force-stop",PKG)
second,_=launch()
check("identity survives process death",first==second)
attempt=adb("shell","am","start","-W","-n",PKG+"/com.capplayer.ui.MainActivity",ok=False)
check("native activity cannot bypass gate","Permission Denial" in attempt or "SecurityException" in attempt or "not exported" in attempt)
adb("shell","input","keyevent","3")
third,_=launch()
check("identity survives background resume",first==third)
crashes=adb("logcat","-d","-b","crash")
check("no fatal Android crash","FATAL EXCEPTION" not in crashes)
result={"status":"PASS","scope":"offline runtime only","checks":checks,"code_persisted":True,"live_activation_verified":False,"playback_verified":False}
print(json.dumps(result,ensure_ascii=False))

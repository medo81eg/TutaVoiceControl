#!/usr/bin/env python3
"""Tuta Voice Control: hands-free Windows control in Arabic and English.

Listens continuously, transcribes locally with faster-whisper (multilingual,
auto language detection), and executes a fixed, safe command set. Say the
wake phrase "يا توتا" / "hey tuta" before a command, or set wake_required
to false in config.json to accept bare commands.
"""
import difflib, json, os, re, subprocess, sys, time, unicodedata, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = json.loads((HERE / "config.json").read_text(encoding="utf-8")) if (HERE / "config.json").exists() else {}

APPS = {
    "chrome": "chrome", "كروم": "chrome", "جوجل كروم": "chrome", "google chrome": "chrome",
    "edge": "msedge", "ايدج": "msedge", "إيدج": "msedge",
    "notepad": "notepad", "المفكرة": "notepad", "مفكرة": "notepad",
    "calculator": "calc", "الآلة الحاسبة": "calc", "الحاسبة": "calc",
    "explorer": "explorer", "مستكشف الملفات": "explorer", "الملفات": "explorer",
    "downloads": str(Path.home() / "Downloads"), "التنزيلات": str(Path.home() / "Downloads"),
    "download": str(Path.home() / "Downloads"),
    "documents": str(Path.home() / "Documents"), "المستندات": str(Path.home() / "Documents"),
    "document": str(Path.home() / "Documents"),
    "desktop": str(Path.home() / "Desktop"), "سطح المكتب": str(Path.home() / "Desktop"),
    "music": str(Path.home() / "Music"), "الموسيقى": str(Path.home() / "Music"),
    "pictures": str(Path.home() / "Pictures"), "صور": str(Path.home() / "Pictures"),
    "photos": str(Path.home() / "Pictures"),
    "videos": str(Path.home() / "Videos"), "الفيديو": str(Path.home() / "Videos"),
    "video": str(Path.home() / "Videos"),
    "settings": "ms-settings:", "الإعدادات": "ms-settings:", "الاعدادات": "ms-settings:",
    "youtube": "https://youtube.com", "يوتيوب": "https://youtube.com",
    "folder": "explorer", "folders": "explorer", "my computer": "explorer",
    "this pc": "explorer", "computer": "explorer",
    "drive d": "D:\\", "folder d": "D:\\", "d drive": "D:\\", "d": "D:\\",
    "drive c": "C:\\", "folder c": "C:\\", "c drive": "C:\\", "c": "C:\\",
    "google": "https://google.com", "جوجل": "https://google.com",
    **CONFIG.get("apps", {}),
}
BUTTONS = {  # spoken name -> possible on-screen labels
    "next": ["next", "التالي"], "التالي": ["التالي", "next"],
    "ok": ["ok", "موافق", "حسناً", "حسنا"], "موافق": ["موافق", "ok"],
    "cancel": ["cancel", "إلغاء", "الغاء"], "إلغاء": ["إلغاء", "cancel"], "الغاء": ["إلغاء", "cancel"],
    "back": ["back", "رجوع", "السابق"], "رجوع": ["رجوع", "back"], "السابق": ["السابق", "back"],
    "finish": ["finish", "إنهاء", "انهاء"], "إنهاء": ["إنهاء", "finish"],
    "yes": ["yes", "نعم"], "نعم": ["نعم", "yes"],
    "no": ["no", "لا"], "لا": ["لا", "no"],
    "save": ["save", "حفظ"], "حفظ": ["حفظ", "save"],
    "close": ["close", "إغلاق", "اغلاق"], "إغلاق": ["إغلاق", "close"],
}
WAKE = ["hi tuta", "all tuta", "يا توتا", "ya tuta", "توتا", "tuta"]
# Confirmation must be a standalone affirmative response. Never treat
# "مش متأكد" / "لا، متأكدش" as approval for shutdown or sleep.
CONFIRM_PHRASES = {"نعم", "ايوه", "yes", "confirm", "ok", "تمام", "موافق"}
CANCEL_PHRASES = {"لا", "لأ", "لا شكرا", "الغاء", "إلغاء", "cancel", "no",
                  "مش متأكد", "لست متأكدا", "not sure"}
pending_confirm = None  # callable waiting for a spoken yes
last_parsed = None  # last command, repeated by "do it"


def confirmation_choice(text):
    """Return True for a clear standalone yes, False for no/cancel, else None."""
    value = norm(text)
    if value in {norm(x) for x in CONFIRM_PHRASES}:
        return True
    if value in {norm(x) for x in CANCEL_PHRASES}:
        return False
    return None


def norm(text):
    text = unicodedata.normalize("NFKC", text.lower()).strip()
    text = re.sub(r"[ً-ٰٟ]", "", text)          # Arabic diacritics
    text = text.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"[^\w\s:/.-]", " ", text).strip()


def parse(text):
    """Return (action, argument) or None. Pure function, unit-tested below."""
    t = norm(text)
    wake = CONFIG.get("wake_required", True)
    if wake:
        for w in WAKE:
            if norm(w) in t:
                t = t.replace(norm(w), " ", 1).strip()
                break
        else:
            return None
    if not t:
        return None
    macros = {norm(k): v for k, v in CONFIG.get("macros", {}).items()}
    if t in macros:
        return ("macro", macros[t])
    for verbs, action in [
        (["افتح", "شغل", "open", "launch", "start"], "open"),
        (["اقفل", "close"], "close_app"),
        (["اضغط", "دوس", "انقر", "click", "press"], "click"),
        (["اكتب", "type", "write"], "type"),
        (["ابحث عن", "دور علي", "دور على", "search for", "search"], "search"),
    ]:
        for v in verbs:
            if t == norm(v) or t.startswith(norm(v) + " "):
                return (action, t[len(norm(v)):].strip())
    simple = {
        "اقفل النافذه": "close_window", "اقفل النافذة": "close_window", "close window": "close_window",
        "اقفل التطبيق": "close_window", "close app": "close_window",
        "صغر النافذه": "minimize", "minimize": "minimize",
        "كبر النافذه": "maximize", "maximize": "maximize",
        "انزل تحت": "scroll_down", "scroll down": "scroll_down",
        "اطلع فوق": "scroll_up", "scroll up": "scroll_up",
        "ارجع ورا": "back_page", "go back": "back_page",
        "حدث الصفحه": "refresh", "refresh": "refresh",
        "علي الصوت": "volume_up", "volume up": "volume_up",
        "وطي الصوت": "volume_down", "volume down": "volume_down",
        "اكتم الصوت": "mute", "mute": "mute",
        "خد لقطه شاشه": "screenshot", "لقطه شاشه": "screenshot", "screenshot": "screenshot",
        "اقفل الجهاز": "shutdown", "shutdown": "shutdown", "shut down": "shutdown",
        "نام": "sleep", "sleep": "sleep",
        "قف": "stop", "stop": "stop", "do it": "repeat",
    }
    simple = {norm(k): v for k, v in simple.items()}
    if t in simple:
        return (simple[t], "")
    if t in {norm(k) for k in BUTTONS}:       # bare "التالي" / "next"
        return ("click", t)
    # Fuzzy fallback: mispronounced English still maps to the nearest command,
    # e.g. "opn chrom" -> open chrome, "clik nekst" -> click next.
    words = t.split()
    if len(words) >= 2:
        verb = difflib.get_close_matches(
            words[0], ["open", "click", "press", "type", "search"],
            n=1, cutoff=0.6)
        if verb:
            rest = " ".join(words[1:])
            pool = list(APPS) if verb[0] == "open" else list(BUTTONS)
            near = difflib.get_close_matches(rest, [norm(k) for k in pool],
                                             n=1, cutoff=0.55)
            action = {"open": "open", "click": "click", "press": "click",
                      "type": "type", "search": "search"}[verb[0]]
            return (action, near[0] if near else rest)
    near = difflib.get_close_matches(t, list(simple), n=1, cutoff=0.65)
    if near:
        return (simple[near[0]], "")
    return None


def speak(msg):
    print(msg, flush=True)
    if CONFIG.get("speak_replies", True):
        try:
            import pyttsx3
            e = pyttsx3.init(); e.say(msg); e.runAndWait()
        except Exception:
            pass


def click_button(name):
    labels = BUTTONS.get(name) or BUTTONS.get(norm(name)) or [name]
    labels = [norm(x) for x in labels]
    try:
        from pywinauto import Desktop
    except Exception:
        return False
    for win in Desktop(backend="uia").windows():
        try:
            for el in win.descendants(control_type="Button"):
                if norm(el.window_text()) in labels:
                    el.click_input(); return True
        except Exception:
            continue
    return False


def execute(action, arg, dry=False):
    global pending_confirm
    if dry:
        return f"{action}:{arg}"
    import pyautogui
    if action == "macro":
        for step in arg:
            p = parse("tuta " + step) if CONFIG.get("wake_required", True) else parse(step)
            if p: execute(*p)
            time.sleep(0.6)
        return "Done"
    if action == "open":
        target = APPS.get(arg) or APPS.get(norm(arg))
        if not target:  # "اليوتيوب" / "الكروم": app name inside the phrase
            target = next((v for k, v in APPS.items() if norm(k) in norm(arg)), None)
        if not target:  # mispronounced app name, e.g. "youtub" -> youtube
            near = difflib.get_close_matches(norm(arg), [norm(k) for k in APPS],
                                             n=1, cutoff=0.55)
            target = APPS.get(near[0]) if near else None
        if not target:  # any folder on the PC, by name, incl. Arabic names
            name = re.sub(r"^(folder|file|ملف|مجلد)\s+", "", norm(arg))
            roots = [Path.home(), Path.home() / "Desktop",
                     Path.home() / "Documents", Path.home() / "Downloads",
                     Path("D:/")]
            found = {}
            for root in roots:
                try:
                    for child in root.iterdir():
                        if child.is_dir():
                            found.setdefault(norm(child.name), str(child))
                except OSError:
                    continue
            hit = found.get(name) or next(
                (v for k, v in found.items() if name and name in k), None)
            if not hit:
                near = difflib.get_close_matches(name, list(found), n=1, cutoff=0.6)
                hit = found.get(near[0]) if near else None
            target = hit or arg
        if str(target).startswith("http"):
            webbrowser.open(target)
        elif os.path.exists(str(target)):
            os.startfile(target)
        else:
            subprocess.Popen(f'start "" "{target}"', shell=True)
        return f"Opened {arg}"
    if action == "close_app":
        if norm(arg) in ("all", "all programs", "all program", "everything",
                         "all apps", "any program", "any programs",
                         "any folder of it", "any folder", "all folders",
                         "كل البرامج", "كل التطبيقات"):
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-Process | Where-Object {$_.MainWindowTitle -and "
                 "$_.ProcessName -notin 'explorer','cmd','powershell'} | "
                 "ForEach-Object {$_.CloseMainWindow() | Out-Null}"],
                capture_output=True)
            return "Closed all programs"
        if norm(arg) in ("window", "app", "النافذه", "التطبيق"):
            pyautogui.hotkey("alt", "f4"); return "Closed"
        procs = {"chrome": "chrome.exe", "google chrome": "chrome.exe",
                 "كروم": "chrome.exe", "edge": "msedge.exe",
                 "notepad": "notepad.exe", "calculator": "CalculatorApp.exe",
                 "explorer": "explorer.exe", "folder": "explorer.exe"}
        proc = procs.get(norm(arg)) or next(
            (v for k, v in procs.items() if k in norm(arg)), None)
        if not proc:
            return f"I do not know how to close {arg}"
        subprocess.run(["taskkill", "/IM", proc], capture_output=True)
        return f"Closed {arg}"
    if action == "click":
        return "Clicked" if click_button(arg) else f"I cannot find the {arg} button"
    if action == "type":
        pyautogui.write(arg, interval=0.01) if arg.isascii() else _type_unicode(arg)
        return "Done typing"
    if action == "search":
        webbrowser.open("https://www.google.com/search?q=" + arg.replace(" ", "+"))
        return f"Searching for {arg}"
    keys = {"close_window": ["alt", "f4"], "minimize": ["win", "down"], "maximize": ["win", "up"],
            "back_page": ["alt", "left"], "refresh": ["f5"], "volume_up": ["volumeup"],
            "volume_down": ["volumedown"], "mute": ["volumemute"]}
    if action in keys:
        pyautogui.hotkey(*keys[action]); return "Done"
    if action == "scroll_down": pyautogui.scroll(-600); return "Done"
    if action == "scroll_up": pyautogui.scroll(600); return "Done"
    if action == "screenshot":
        path = Path.home() / "Pictures" / f"tuta-{int(time.time())}.png"
        pyautogui.screenshot(str(path)); return f"Screenshot saved as {path.name}"
    if action in ("shutdown", "sleep"):
        cmd = "shutdown /s /t 5" if action == "shutdown" else "rundll32.exe powrprof.dll,SetSuspendState 0,1,0"
        pending_confirm = lambda: subprocess.Popen(cmd, shell=True)
        return "Are you sure? Say yes to confirm"
    if action == "stop":
        speak("OK, stopping"); os._exit(0)
    return "I did not understand that command"


def _type_unicode(text):  # pyautogui.write cannot type Arabic; paste instead
    subprocess.run("clip", input=text.encode("utf-16le"), shell=True)
    import pyautogui; pyautogui.hotkey("ctrl", "v")


def listen_loop():
    import numpy as np, sounddevice as sd
    from faster_whisper import WhisperModel
    model = WhisperModel(CONFIG.get("model", "small"), device="cpu", compute_type="int8")
    speak("Tuta is listening. Say: Hi Tuta, then your command")
    sr, buf, silent, armed = 16000, [], 0, False
    with sd.InputStream(samplerate=sr, channels=1, dtype="float32") as stream:
        while True:
            chunk, _ = stream.read(sr // 10)  # 0.1s
            loud = float(np.sqrt(np.mean(chunk * chunk))) > float(CONFIG.get("voice_threshold", 0.008))
            if loud:
                buf.append(chunk[:, 0]); silent = 0
            elif buf:
                # Keep quiet frames after speech so short pauses between words
                # do not cause Whisper to receive a chopped-up audio signal.
                buf.append(chunk[:, 0])
                silent += 1
                if silent >= 10:  # 1.0s of silence ends the utterance
                    audio = np.concatenate(buf); buf, silent = [], 0
                    if len(audio) < sr // 3:
                        continue
                    def hear(lang=CONFIG.get("language", "auto")):
                        # faster-whisper uses None for automatic language detection.
                        if lang in ("auto", ""):
                            lang = None
                        segments, _ = model.transcribe(
                            audio, vad_filter=True, beam_size=2, condition_on_previous_text=False, language=lang,
                            initial_prompt="يا توتا افتح جوجل كروم افتح يوتيوب افتح التنزيلات "
                                           "اكتب مرحبا اضغط التالي. Hey Tuta, open Google Chrome, "
                                           "open YouTube, open Downloads, click next.")
                        return " ".join(s.text for s in segments).strip()
                    text = hear()
                    if not text:
                        continue
                    print("Heard:", text, flush=True)
                    global pending_confirm
                    if pending_confirm:
                        choice = confirmation_choice(text)
                        if choice is True:
                            pending_confirm()
                            pending_confirm = None
                            continue
                        if choice is False:
                            pending_confirm = None
                            speak("تم إلغاء العملية")
                            continue
                        # Unrelated speech must never approve a dangerous action.
                        speak("لم أفهم التأكيد. قل نعم للتنفيذ أو لا للإلغاء")
                        continue
                    was_armed, armed = armed, False
                    parsed = parse(("tuta " + text) if was_armed else text)
                    # The wake word can be recognized as its own utterance.
                    # Arm the next utterance instead of requiring one breath.
                    greet = {"hi", "hey", "all", "يا", "ya", "tuta", "tutta", "توتا", "", "."}
                    rest = norm(text)
                    for w in WAKE:
                        rest = rest.replace(norm(w), " ")
                    if not parsed and not was_armed and \
                            set(rest.split()) <= greet and \
                            any(norm(w) in norm(text) for w in WAKE):
                        armed = True
                        speak("Yes, I am listening")
                        continue
                    if not parsed:
                        # English first; Arabic retry for Arabic folder names
                        for lang in ("ar",):
                            retry = hear(lang)
                            print("Heard:", retry, flush=True)
                            again = parse(("tuta " + retry) if was_armed else retry)
                            if again:
                                parsed = again
                                break
                    if parsed:
                        global last_parsed
                        if parsed[0] == "repeat":
                            parsed = last_parsed
                        if parsed:
                            last_parsed = parsed
                        try:
                            speak(execute(*parsed) if parsed else
                                  "Nothing to repeat")
                        except Exception as e:
                            print("Error:", e, flush=True)


def self_test():
    cases = {
        "hi tuta open chrome": ("open", "chrome"),
        "tuta open youtube": ("open", "youtube"),
        "tuta click next": ("click", "next"),
        "tuta scroll down": ("scroll_down", ""),
        "open chrome": None,  # no wake phrase
    }
    for text, want in cases.items():
        got = parse(text)
        assert got == want, (text, got, want)
    confirmation_cases = {
        "نعم": True, "ايوه": True, "yes": True, "تمام": True,
        "لا": False, "مش متأكد": False, "لا شكرا": False,
        "not sure": None, "نعم نفذ الأمر": None, "متأكد": None,
    }
    for text, want in confirmation_cases.items():
        got = confirmation_choice(text)
        assert got == want, (text, got, want)
    print("self-test ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        self_test()
    elif sys.platform != "win32":
        print("البرنامج ده لويندوز. شغل --test للاختبار بس.")
    else:
        listen_loop()

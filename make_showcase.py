from __future__ import annotations

import math
import os
import subprocess
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "_video_build"
BUILD.mkdir(exist_ok=True)
W, H = 1080, 1920
PAPER, INK, MUTED, LINE, ACID, PINK, BLUE = "#f5f4ef", "#171717", "#77766f", "#d9d8d1", "#d8ff36", "#ff796c", "#c5d9ff"
FONT = r"C:\Windows\Fonts\Arial.ttf"
BOLD = r"C:\Windows\Fonts\Arialbd.ttf"
MONO = r"C:\Windows\Fonts\consola.ttf"

def font(size: int, weight: str = "regular") -> ImageFont.FreeTypeFont:
    path = BOLD if weight == "bold" else MONO if weight == "mono" else FONT
    return ImageFont.truetype(path, size)

def rounded(draw: ImageDraw.ImageDraw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def text(draw, xy, value, size, fill=INK, weight="regular", spacing=0, anchor=None):
    draw.text(xy, value, font=font(size, weight), fill=fill, spacing=spacing, anchor=anchor)

def multiline(draw, xy, lines, size, fill=INK, weight="bold", gap=0):
    x, y = xy
    for line in lines:
        text(draw, (x, y), line, size, fill, weight)
        y += size + gap

def phone(draw, box=(213, 585, 867, 1730), mode="home"):
    x1, y1, x2, y2 = box
    rounded(draw, (x1, y1, x2, y2), 63, "#101010")
    rounded(draw, (x1 + 13, y1 + 13, x2 - 13, y2 - 13), 53, PAPER)
    sx1, sy1, sx2, sy2 = x1 + 34, y1 + 38, x2 - 34, y2 - 34
    # Status area and camera island
    text(draw, (sx1 + 16, sy1 + 2), "9:41", 18, INK, "bold")
    rounded(draw, (x1 + 245, y1 + 21, x1 + 408, y1 + 52), 17, "#101010")
    text(draw, (sx2 - 63, sy1 + 2), "●●●  ▰", 16, INK, "bold")
    sy = sy1 + 45
    # Compact app nav
    text(draw, (sx1 + 12, sy), "AH", 36, INK, "bold")
    rounded(draw, (sx2 - 91, sy + 3, sx2 - 8, sy + 39), 18, "#ffffff", LINE, 2)
    text(draw, (sx2 - 49, sy + 20), "◐ LIGHT", 13, INK, "mono", anchor="mm")
    draw.line((sx1 + 10, sy + 56, sx2 - 10, sy + 56), fill=LINE, width=2)
    sy += 80
    if mode == "home":
        text(draw, (sx1 + 14, sy), "✳  NORTHSTAR COLLEGE PRESENTS", 15, MUTED, "mono")
        multiline(draw, (sx1 + 10, sy + 44), ["MAKE SOME", "NOISE."], 69, INK, "bold", -2)
        text(draw, (sx1 + 13, sy + 210), "THREE DAYS. ONE CAMPUS.", 18, MUTED, "mono")
        rounded(draw, (sx1 + 12, sy + 270, sx2 - 12, sy + 534), 22, INK)
        # Fest poster motif
        draw.ellipse((sx1 + 215, sy + 305, sx1 + 415, sy + 505), fill=ACID)
        draw.ellipse((sx1 + 270, sy + 360, sx1 + 360, sy + 450), fill=INK)
        text(draw, (sx1 + 33, sy + 299), "LIVE\nLOUD", 40, PAPER, "bold", 2)
        text(draw, (sx1 + 35, sy + 402), "19 — 21 FEB 2027", 14, PAPER, "mono")
        text(draw, (sx1 + 15, sy + 565), "THE COUNTDOWN IS ON", 16, MUTED, "mono")
        rounded(draw, (sx1 + 12, sy + 600, sx2 - 12, sy + 720), 18, ACID)
        text(draw, (sx1 + 38, sy + 625), "086", 69, INK, "bold")
        text(draw, (sx1 + 232, sy + 661), "DAYS   :   HOURS   :   MIN", 13, INK, "mono")
        rounded(draw, (sx1 + 12, sy + 756, sx2 - 12, sy + 817), 6, INK)
        text(draw, (sx1 + 35, sy + 786), "FIND YOUR THING  ↘", 17, PAPER, "mono", anchor="lm")
    elif mode in {"events", "events_india", "events_world"}:
        text(draw, (sx1 + 12, sy), "COMMUNITY BOARD / WORLDWIDE", 15, MUTED, "mono")
        multiline(draw, (sx1 + 10, sy + 40), ["COLLEGE, MEET", "COLLEGE."], 49, INK, "bold", -1)
        rounded(draw, (sx1 + 12, sy + 152, sx2 - 12, sy + 209), 8, "#ffffff", LINE, 2)
        text(draw, (sx1 + 31, sy + 181), "⌕  SEARCH COLLEGE, CITY, EVENT...", 13, MUTED, "mono", anchor="lm")
        if mode == "events_india":
            cards = [
                ("03 DEC 2026 · INDIA", "AISTHERA ’26", "Yenepoya · Mangalore", ACID),
                ("03–05 DEC 2026 · INDIA", "AVIRAT NXT 2026", "NIELIT · Gorakhpur", PINK),
                ("16–18 DEC 2026 · INDIA", "TECHFEST 2026", "IIT Bombay · Mumbai", BLUE),
            ]
        elif mode == "events_world":
            cards = [
                ("17 APR 2027 · USA", "PURDUE SPRING FEST", "West Lafayette · Purdue", ACID),
                ("23–25 APR 2027 · USA", "SPRINGFEST WEEKEND", "Rochester · University of Rochester", PINK),
                ("22–25 FEB 2027 · AUSTRALIA", "OWEEK FESTIVAL", "Monash University · Clayton", BLUE),
            ]
        else:
            cards = [
                ("03 DEC 2026 · INDIA", "AISTHERA ’26", "Yenepoya · Mangalore", ACID),
                ("16–18 DEC 2026 · INDIA", "TECHFEST 2026", "IIT Bombay · Mumbai", PINK),
                ("22–25 FEB 2027 · AUSTRALIA", "OWEEK FESTIVAL", "Monash · Clayton", BLUE),
            ]
        cy = sy + 237
        for stamp, title, venue, tint in cards:
            rounded(draw, (sx1 + 12, cy, sx2 - 12, cy + 171), 14, "#ffffff", LINE, 2)
            rounded(draw, (sx1 + 24, cy + 18, sx1 + 39, cy + 153), 7, tint)
            text(draw, (sx1 + 57, cy + 20), stamp, 12, MUTED, "mono")
            text(draw, (sx1 + 57, cy + 52), title, 26, INK, "bold")
            text(draw, (sx1 + 57, cy + 91), venue, 17, MUTED)
            text(draw, (sx1 + 57, cy + 133), "OFFICIAL EVENT INFO ↗", 12, INK, "mono")
            cy += 187
        text(draw, (sx1 + 17, cy + 11), "INDIA · USA · AUSTRALIA · MORE EVERY DAY", 13, MUTED, "mono")
    elif mode == "schedule":
        text(draw, (sx1 + 12, sy), "02 / MAKE A PLAN (OR DON'T)", 15, MUTED, "mono")
        multiline(draw, (sx1 + 10, sy + 40), ["YOUR DAY,", "YOUR CALL."], 61, INK, "bold", -1)
        tabs_y = sy + 193
        for i, label in enumerate(("DAY 01", "DAY 02", "DAY 03")):
            x = sx1 + 12 + i * 157
            rounded(draw, (x, tabs_y, x + 142, tabs_y + 52), 27, INK if i == 0 else PAPER, INK, 2)
            text(draw, (x + 71, tabs_y + 26), label, 14, PAPER if i == 0 else INK, "mono", anchor="mm")
        rows = [("10:00", "CAMPUS WAKES UP", "Main Quad · Come as you are"), ("12:00", "MAKE IT / BREAK IT", "Art Room · Drop in anytime"), ("15:30", "LIGHTS, CAMERA, ACTION", "Auditorium · Doors at 3"), ("19:00", "BATTLE OF THE BANDS", "Main Stage · Bring your voice")]
        yy = tabs_y + 93
        for time, title, place in rows:
            draw.line((sx1 + 12, yy, sx2 - 12, yy), fill=LINE, width=2)
            text(draw, (sx1 + 18, yy + 28), time, 18, MUTED, "mono")
            text(draw, (sx1 + 123, yy + 21), title, 20, INK, "bold")
            text(draw, (sx1 + 123, yy + 55), place, 15, MUTED)
            yy += 124
        draw.line((sx1 + 12, yy, sx2 - 12, yy), fill=LINE, width=2)
        rounded(draw, (sx1 + 12, yy + 35, sx2 - 12, yy + 116), 10, ACID)
        text(draw, (sx1 + 31, yy + 76), "THREE DAYS. SO MANY GOOD PLANS.", 15, INK, "mono", anchor="lm")
    elif mode == "rsvp":
        text(draw, (sx1 + 12, sy), "SAVE YOUR SPOT / KEEP THE ADDRESS", 15, MUTED, "mono")
        multiline(draw, (sx1 + 10, sy + 43), ["SHOW UP", "TOGETHER."], 64, INK, "bold", -2)
        rounded(draw, (sx1 + 12, sy + 206, sx2 - 12, sy + 520), 16, "#ffffff", LINE, 2)
        rounded(draw, (sx1 + 31, sy + 226, sx1 + 94, sy + 289), 31, ACID)
        text(draw, (sx1 + 62, sy + 257), "✳", 30, INK, "bold", anchor="mm")
        text(draw, (sx1 + 114, sy + 228), "Purdue University", 15, MUTED)
        text(draw, (sx1 + 31, sy + 308), "PURDUE SPRING FEST", 27, INK, "bold")
        text(draw, (sx1 + 31, sy + 350), "17 APR 2027 · WEST LAFAYETTE", 13, MUTED, "mono")
        text(draw, (sx1 + 31, sy + 391), "Purdue Agriculture · Memorial Mall", 15, MUTED)
        rounded(draw, (sx1 + 31, sy + 442, sx2 - 31, sy + 497), 6, INK)
        text(draw, (sx1 + 52, sy + 469), "REGISTER  ·  0 GOING", 15, PAPER, "mono", anchor="lm")
        # Notification-style confirmation card
        rounded(draw, (sx1 + 18, sy + 563, sx2 - 18, sy + 744), 20, "#ffffff", LINE, 2)
        rounded(draw, (sx1 + 35, sy + 581, sx1 + 77, sy + 623), 13, INK)
        text(draw, (sx1 + 56, sy + 602), "AH", 16, PAPER, "bold", anchor="mm")
        text(draw, (sx1 + 94, sy + 586), "AFTERHOURS · NOW", 12, MUTED, "mono")
        text(draw, (sx1 + 35, sy + 640), "Registration confirmed", 19, INK, "bold")
        text(draw, (sx1 + 35, sy + 674), "Purdue Spring Fest · West Lafayette", 15, INK)
        text(draw, (sx1 + 35, sy + 708), "Location saved with your RSVP.", 14, MUTED)
        text(draw, (sx1 + 20, sy + 785), "YOUR RSVPS + EVENT PLACES, SAVED IN YOUR ACCOUNT", 13, MUTED, "mono")
    elif mode == "community":
        text(draw, (sx1 + 12, sy), "OPEN TO STUDENTS EVERYWHERE", 15, MUTED, "mono")
        multiline(draw, (sx1 + 10, sy + 45), ["YOUR CAMPUS", "HAS A STORY."], 60, INK, "bold", -1)
        text(draw, (sx1 + 14, sy + 186), "PUT IT ON THE WORLDWIDE BOARD.", 16, MUTED, "mono")
        rounded(draw, (sx1 + 12, sy + 236, sx2 - 12, sy + 646), 16, "#ffffff", LINE, 2)
        text(draw, (sx1 + 36, sy + 262), "＋  ADD AN EVENT", 18, INK, "mono")
        draw.line((sx1 + 31, sy + 302, sx2 - 31, sy + 302), fill=LINE, width=2)
        fields = [("COUNTRY", "India, Brazil, Japan…"), ("CITY", "Where it happens"), ("YOUR COLLEGE", "College or university"), ("EVENT NAME", "Your festival, your way"), ("DATE", "Pick the day"), ("LOCATION", "Campus / venue")]
        yy = sy + 326
        for label, value in fields:
            text(draw, (sx1 + 35, yy), label, 11, MUTED, "mono")
            rounded(draw, (sx1 + 31, yy + 21, sx2 - 31, yy + 63), 4, PAPER, LINE, 1)
            text(draw, (sx1 + 44, yy + 42), value, 13, MUTED, "regular", anchor="lm")
            yy += 82
        rounded(draw, (sx1 + 31, yy + 3, sx2 - 31, yy + 62), 5, INK)
        text(draw, (sx1 + 53, yy + 32), "SAVE EVENT  ↗", 15, PAPER, "mono", anchor="lm")
        text(draw, (sx1 + 20, sy + 705), "SEARCH BY COLLEGE · CITY · COUNTRY", 14, MUTED, "mono")
        text(draw, (sx1 + 20, sy + 754), "ONE SHARED BOARD. STUDENT-POWERED.", 14, INK, "mono")

def draw_scene(index: int, title_lines: list[str], kicker: str, sub: str, mode: str, dark: bool):
    bg, fg, muted = (INK, PAPER, "#aaa99f") if dark else (PAPER, INK, MUTED)
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    # Editorial line and running folio
    d.rectangle((64, 78, 125, 88), fill=ACID)
    text(d, (148, 66), "AFTERHOURS   /   NORTHSTAR FEST APP", 20, fg, "mono")
    text(d, (1016, 66), f"{index:02d} / 10", 18, muted, "mono", anchor="ra")
    d.line((64, 117, 1016, 117), fill="#474747" if dark else LINE, width=2)
    text(d, (70, 168), kicker.upper(), 19, ACID if dark else "#536500", "mono")
    multiline(d, (64, 218), title_lines, 89 if max(map(len, title_lines)) < 18 else 77, fg, "bold", -2)
    text(d, (70, 430), sub, 25, muted, "regular")
    # handset is presented like a product screen, not a claimed live recording
    phone(d, mode=mode)
    # Tiny footer anchors the preview to the app
    d.line((64, 1790, 1016, 1790), fill="#474747" if dark else LINE, width=2)
    text(d, (70, 1814), "EVENTS  ·  COUNTDOWN  ·  SCHEDULE  ·  COMMUNITY", 16, muted, "mono")
    text(d, (1010, 1814), "AFTERHOURS", 16, fg, "mono", anchor="ra")
    return img

SCENES = [
    ("AFTERHOURS / COLLEGE FEST APP", ["A FEST APP", "FOR ALL OF US."], "A student-first way to find the events that make campus feel alive.", "home", False),
    ("YOUR CAMPUS, TURNED UP", ["MAKE SOME", "NOISE."], "Three days. One campus. A thousand reasons to show up.", "home", True),
    ("A LITTLE ANTICIPATION", ["THE COUNTDOWN", "IS ON."], "A live countdown makes the next big campus moment feel close.", "home", False),
    ("REAL EVENTS / INDIA", ["FIND A FEST", "CLOSE TO HOME."], "Browse dates, cities, college names and official event links.", "events_india", True),
    ("REAL EVENTS / AROUND THE WORLD", ["YOUR NEXT FEST", "COULD BE ANYWHERE."], "Discover college events in the US, Australia and beyond.", "events_world", False),
    ("A PLAN THAT FITS YOUR PHONE", ["YOUR DAY.", "YOUR CALL."], "Switch days and scan the schedule in a quick thumb scroll.", "schedule", True),
    ("STUDENT-POWERED", ["PUT YOUR", "CAMPUS ON."], "Sign in and add a college event for students everywhere to find.", "community", False),
    ("RSVP + EVENT DETAILS", ["SAVE YOUR", "SPOT."], "Store your place on the app's attendee list with the location.", "rsvp", True),
    ("LOCATION IN YOUR POCKET", ["KNOW WHERE", "TO SHOW UP."], "Allow browser notifications to get an immediate RSVP confirmation.", "rsvp", False),
    ("AFTERHOURS", ["EVENTS ARE", "BETTER TOGETHER."], "A shared board for campus stories, big nights and new friends.", "home", True),
]

def make_audio(path: Path, seconds: float):
    # Original, quiet, royalty-free synth pulse composed from simple tones.
    rate = 44100
    total = int(seconds * rate)
    data = bytearray()
    bpm = 112
    beat = 60 / bpm
    chord = [130.81, 164.81, 196.00, 261.63]
    for n in range(total):
        t = n / rate
        phase = t % beat
        beat_no = int(t / beat)
        # Rounded kick and a soft, bright repeating arpeggio.
        kick = math.sin(2 * math.pi * (55 - 20 * min(phase / .18, 1)) * phase) * math.exp(-phase * 24) if phase < .22 else 0
        note = chord[(int(t / (beat / 2)) + beat_no // 4) % len(chord)]
        arpeggio = math.sin(2 * math.pi * note * t) * .12 + math.sin(2 * math.pi * note * 2 * t) * .035
        clap_phase = (t - beat * .5) % (beat * 2)
        clap = (math.sin(2 * math.pi * 1733 * t) + math.sin(2 * math.pi * 2321 * t)) * math.exp(-clap_phase * 34) * .045
        fade = min(1, t / .7, (seconds - t) / 1.0)
        sample = max(-1, min(1, (kick * .34 + arpeggio + clap) * max(0, fade)))
        value = int(sample * 32767)
        data.extend((value & 255, (value >> 8) & 255, value & 255, (value >> 8) & 255))
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(data)

def main():
    stills = []
    for i, (kicker, title, sub, mode, dark) in enumerate(SCENES, 1):
        image = draw_scene(i, title, kicker, sub, mode, dark)
        target = BUILD / f"scene-{i:02d}.png"
        image.save(target)
        stills.append(target)
        if i == 1:
            image.save(ROOT / "afterhours-showcase-cover.png")
    duration = 12.0
    audio = BUILD / "original-pulse.wav"
    make_audio(audio, duration * len(stills))
    ffmpeg = r"C:\Users\kulde\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.2-full_build\bin\ffmpeg.exe"
    command = [ffmpeg, "-y"]
    for p in stills:
        command += ["-loop", "1", "-framerate", "30", "-t", str(duration), "-i", str(p)]
    command += ["-i", str(audio)]
    filters = []
    for i in range(len(stills)):
        filters.append(f"[{i}:v]zoompan=z='min(zoom+0.00010,1.04)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=30,fade=t=in:st=0:d=0.30,fade=t=out:st=11.65:d=0.30,setsar=1,format=yuv420p[v{i}]")
    vinputs = "".join(f"[v{i}]" for i in range(len(stills)))
    filters.append(f"{vinputs}concat=n={len(stills)}:v=1:a=0[vout]")
    command += ["-filter_complex", ";".join(filters), "-map", "[vout]", "-map", f"{len(stills)}:a", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", str(ROOT / "afterhours-showcase-draft.mp4")]
    subprocess.run(command, check=True)

if __name__ == "__main__":
    main()

"""Синтезирует public/sfx.wav по src/timing.json. Только эффекты: без музыки и голоса."""
import json, wave, numpy as np
SR = 48000
rng = np.random.default_rng(7)
T = lambda d: np.arange(int(d * SR)) / SR
def env(n, a=0.005, r=0.1):
    e = np.ones(n); na, nr = int(a*SR), int(r*SR)
    if na: e[:na] *= np.linspace(0, 1, na)[:n]
    if nr: e[-nr:] *= np.linspace(1, 0, nr)[-n:] ** 2
    return e
def osc(f, d, kind="sin"):
    t = T(d); f = np.broadcast_to(f, t.shape)
    ph = 2*np.pi*np.cumsum(f)/SR
    if kind == "sq": return np.sign(np.sin(ph))*0.5
    if kind == "saw": return ((ph/(2*np.pi)) % 1)*2-1
    return np.sin(ph)
def sw(a, b, d): return a*(b/a)**(T(d)/d)
def band(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1/SR)
    X *= 1/(1+(lo/np.maximum(f, 1))**6) / (1+(f/hi)**6)
    return np.fft.irfft(X, len(x))
def noise(d, lo=100, hi=12000): return band(rng.standard_normal(len(T(d))), lo, hi)
def dec(d, tau): return np.exp(-T(d)/tau)
def add(y, x, at=0.0, g=1.0):
    i = int(at*SR); n = min(len(x), len(y)-i)
    if n > 0: y[i:i+n] += x[:n]*g
def buf(d): return np.zeros(len(T(d)))
def tone(f, d, tau, kind="sin"): return osc(f, d, kind)*dec(d, tau)*env(len(T(d)), 0.003, 0.02)
def seq(notes, step, d=0.25, tau=0.08, h=0.25):
    y = buf(step*len(notes)+d)
    for i, f in enumerate(notes):
        add(y, tone(f, d, tau)+h*tone(f*2.01, d, tau*0.6), i*step)
    return y
def whoosh(d, lo, hi, peak=0.6):
    n = len(T(d)); x = rng.standard_normal(n); y = np.zeros(n)
    bands = 6
    for i in range(bands):
        c = lo*(hi/lo)**(i/(bands-1))
        w = np.exp(-((np.linspace(0, 1, n)-i/(bands-1))/0.18)**2)
        y += band(x, c*0.6, c*1.5)*w
    pos = np.linspace(0, 1, n)
    return y*np.where(pos < peak, (pos/peak)**2, ((1-pos)/(1-peak))**2)*2.5
def impact(f, d, tau, crunch=0.3):
    y = osc(sw(f*2.6, f, d), d)*dec(d, tau)
    add(y, noise(0.18, 200, 5000)*dec(0.18, 0.03), 0, crunch)
    return np.tanh(y*1.6)*env(len(y), 0.001, 0.1)
def click(f=2400, body=900):
    y = buf(0.09); add(y, noise(0.012, 1500, 11000)*dec(0.012, 0.003), 0, 1.2); add(y, tone(body, 0.03, 0.006)); add(y, tone(f, 0.02, 0.004), 0.05, 0.6); return y
def keys(n, gap, lo, hi):
    y = buf(n*gap+0.1)
    for i in range(n):
        k = noise(0.03, lo*rng.uniform(.8, 1.3), hi*rng.uniform(.8, 1.2))*dec(0.03, 0.006)
        add(k, tone(rng.uniform(160, 320), 0.03, 0.008), 0, 0.5)
        add(y, k, i*gap+rng.uniform(0, gap*0.5), rng.uniform(.6, 1.1))
    return y
def glitch(d, base):
    y = buf(d); t = 0
    while t < d-0.02:
        l = rng.uniform(0.012, 0.05)
        x = osc(base*rng.choice([0.5, 1, 2.7, 5, 9]), l, "sq") if rng.random() < .5 else np.round(noise(l, 500, 9000)*4)/4
        add(y, x*env(len(x), .001, .004), t, rng.uniform(.3, .8)); t += l+rng.uniform(0, .02)
    return y
def servo(d, f0, f1):
    f = np.concatenate([sw(f0, f1, d*.35), np.full(len(T(d*.3)), f1), sw(f1, f0*0.8, d*.35)])
    n = len(f); dd = n/SR
    y = band(osc(f, dd, "saw")+0.5*osc(f*1.51, dd, "sq"), 150, 3500)
    return y*(0.8+0.2*np.sin(2*np.pi*38*T(dd)[:len(y)]))*env(len(y), .04, .08)
def holo(f, d):
    t = T(d); y = sum(np.sin(2*np.pi*f*k*t + 3*np.sin(2*np.pi*(7+k)*t))/k for k in (1, 1.5, 2.02))
    return y*env(len(t), .06, d*.6)*0.5 + noise(d, 5000, 12000)*env(len(t), .1, d*.7)*0.25
def data(d, lo, hi, rate):
    y = buf(d)
    for i in range(int(d*rate)): add(y, tone(rng.uniform(lo, hi), 0.028, 0.01), i/rate, rng.uniform(.25, .8))
    return y

def make(kind):
    if kind == "startup":
        y = buf(1.4); add(y, osc(sw(45, 420, 1.1), 1.1)*env(len(T(1.1)), .5, .2), 0, .6); add(y, data(1.0, 1500, 5000, 22), .2, .35); add(y, click(3000, 500), 0); return y
    if kind == "tick": return seq([1975, 1975], .28, .08, .02, 0)
    if kind == "impact_soft": return impact(70, .8, .25, .15)
    if kind == "impact_big":
        y = buf(2); add(y, whoosh(.4, 300, 6000, .95), 0, .7); add(y, impact(42, 1.6, .5, .6), .36); return y
    if kind == "impact_mid": return impact(95, .6, .14, .45)
    if kind == "impact_final":
        y = buf(2.2); add(y, impact(36, 2.2, .7, .5)); add(y, noise(1.5, 3000, 11000)*dec(1.5, .3), 0, .25); return y
    if kind == "notify": return seq([880, 1318], .11, .5, .14)
    if kind == "notify2": return seq([1046, 784, 1568], .09, .35, .1)
    if kind == "riser_hit":
        y = buf(1.0); add(y, osc(sw(200, 1600, .35), .35)*env(len(T(.35)), .3, .02), 0, .4); add(y, impact(60, .6, .2), .34); return y
    if kind == "whoosh_down": return whoosh(1.1, 7000, 150, .55)
    if kind == "mech_slide":
        y = buf(1.2)
        for i in range(4): add(y, servo(.35, 110+i*25, 260+i*40), i*.15, .5); add(y, impact(150, .15, .03, .5), .3+i*.15, .4)
        return y
    if kind == "ui_pop": return seq([520, 780, 660], .22, .12, .025)
    if kind == "sweep": y = buf(.8); add(y, whoosh(.8, 1200, 11000, .5), 0, .7); add(y, holo(1400, .8), 0, .2); return y
    if kind == "register":
        y = buf(1.2); add(y, click(1800, 300)); add(y, impact(180, .15, .03, .6), .07, .5); add(y, seq([2093, 2637, 3520], .03, .7, .2), .12, .8); return y
    if kind == "scan": return osc(1200+500*np.sin(2*np.pi*2.2*T(1.4)), 1.4)*env(len(T(1.4)), .1, .5)*.35 + noise(1.4, 4000, 9000)*(0.5+0.5*np.sin(2*np.pi*14*T(1.4)))*env(len(T(1.4)), .1, .5)*.3
    if kind == "ui_open": return seq([392, 587], .05, .15, .04)
    if kind == "ui_open2": y = whoosh(.18, 800, 3000); add(y, tone(740, .12, .03)); return y
    if kind == "ui_open3": return seq([988, 659, 880], .04, .1, .03)
    if kind == "typing": return keys(18, .08, 900, 6000)
    if kind == "glitch": return glitch(.5, 220)
    if kind == "holo": return holo(330, .8)
    if kind == "holo2": y = buf(.65); add(y, holo(440, .65), 0, .7); add(y, whoosh(.3, 500, 5000), 0, .3); return y
    if kind == "holo3": y = holo(587, .7); add(y, seq([1760, 2349], .06, .2, .05), .1, .5); return y
    if kind == "power_up":
        y = buf(1.2); add(y, osc(sw(60, 700, .6), .6, "saw")*env(len(T(.6)), .4, .05), 0, .25); add(y, impact(80, .6, .2), .55); return y
    if kind == "data_link": y = data(1.2, 700, 3800, 30); return y*env(len(y), .05, .3)
    if kind == "confirm": return seq([659, 988], .12, .45, .14)
    if kind == "interface": y = whoosh(.35, 400, 4000); add(y, seq([523, 784, 1046], .06, .2, .05), .12); return y
    if kind == "click": return click()
    if kind == "pop1": return osc(sw(300, 900, .12), .12)*dec(.12, .04)
    if kind == "pop2": return osc(sw(1100, 500, .1), .1)*dec(.1, .035)+noise(.1, 3000, 8000)*dec(.1, .01)
    if kind == "pop3": return seq([700, 1400], .045, .09, .025)
    if kind == "pop4": return osc(sw(250, 1500, .18), .18, "sq")*dec(.18, .05)*.6
    if kind == "assemble":
        y = buf(1.0)
        for i in range(5): add(y, click(1200+i*500, 300+i*160), i*.11)
        add(y, whoosh(.5, 600, 5000, .8), 0, .5); add(y, impact(120, .3, .08), .55, .7); return y
    if kind == "typing_fast": return keys(40, .037, 1800, 9000)*.8
    if kind == "success": return seq([523, 659, 784, 1046], .07, .5, .16)
    if kind == "sweep2": return whoosh(.6, 3000, 600, .4)
    if kind.startswith("send"):
        i = int(kind[-1]); y = whoosh(.6+i*.05, 250*i, 2500+1800*i, .7); add(y, tone(600+240*i, .2, .05), .42, .9); add(y, click(2000+500*i, 700), .5, .5); return y
    if kind == "click_soft": return click(1700, 600)*.8
    if kind == "sparkle":
        y = buf(1.4)
        for i in range(16): add(y, tone(rng.uniform(2200, 6000), .15, .04), i*.07+rng.uniform(0, .03), rng.uniform(.2, .5))
        return y
    if kind == "confirm2": return seq([784, 1175, 1568], .09, .4, .12)
    if kind == "ui_slide": y = buf(.45); add(y, whoosh(.45, 500, 3000, .7)); add(y, click(900, 250), .33, .6); return y
    if kind == "msg_in": return seq([740, 1109], .08, .3, .09)
    if kind == "msg_in2": return seq([932, 1397], .06, .25, .07, .5)
    if kind == "analyze": y = data(1.1, 1800, 4200, 40)*.7; add(y, osc(sw(300, 1500, 1.1), 1.1)*env(len(T(1.1)), .2, .3), 0, .2); return y
    if kind == "keys_soft": return keys(9, .09, 500, 3500)*.7
    if kind == "msg_out": y = whoosh(.25, 900, 5000, .8); add(y, osc(sw(500, 1300, .12), .12)*dec(.12, .05), .14, .8); return y
    if kind == "msg_out2": y = buf(.4); add(y, osc(sw(1400, 700, .09), .09)*dec(.09, .04)); add(y, osc(sw(700, 1900, .14), .14)*dec(.14, .06), .09); return y
    if kind == "chime": return seq([1318, 1661, 1976], .1, .8, .25, .1)
    if kind == "servo": return servo(1.0, 140, 520)
    if kind == "clamp": y = servo(.25, 500, 900)*.6; y = np.pad(y, (0, int(.3*SR))); add(y, impact(210, .25, .04, .9), .2); add(y, tone(1900, .1, .02), .2, .4); return y
    if kind == "conveyor":
        d = 1.8; y = band(osc(72, d, "saw"), 50, 700)*.5*env(len(T(d)), .2, .4)
        for i in range(12): add(y, impact(260, .06, .012, .4), i*.14, .35)
        return y
    if kind == "laser": return (osc(sw(3200, 900, .22), .22, "sq")*.35+noise(.22, 6000, 12000)*.3)*env(len(T(.22)), .002, .05)
    if kind == "thud": y = impact(68, .5, .1, .7); add(y, noise(.25, 300, 2000)*dec(.25, .05), .02, .5); return y
    if kind == "engine":
        d = 1.8; f = np.concatenate([np.full(len(T(.5)), 55.0), sw(55, 140, 1.3)])
        y = band(osc(f, len(f)/SR, "saw"), 40, 900)*(0.7+0.3*osc(f/4, len(f)/SR))
        y *= env(len(y), .2, .5); add(y, whoosh(len(y)/SR, 200, 1500, .7), 0, .4); return y
    if kind == "confirm3": return seq([1175, 1568, 1175, 2093], .08, .3, .08)
    if kind == "interface2": y = holo(220, .5)*.5; add(y, seq([698, 1397], .09, .2, .06), .08); return y
    if kind == "blueprint": y = buf(.9); add(y, data(.8, 3000, 7000, 45), 0, .45); add(y, whoosh(.9, 2000, 8000), 0, .4); return y
    if kind == "snap1": y = whoosh(.2, 1500, 5000, .8); add(y, click(2800, 500), .15); return y
    if kind == "snap2": y = whoosh(.35, 200, 2000, .85); add(y, impact(140, .2, .05, .5), .29, .8); return y
    if kind == "snap3":
        y = buf(.8)
        for i in range(4): add(y, tone(440*2**(i/4), .12, .03, "sq"), i*.14, .4); add(y, click(1500+i*300, 800), i*.14, .5)
        return y
    if kind == "morph": y = (osc(sw(900, 180, .7), .7)+osc(sw(905, 183, .7), .7))*.35*env(len(T(.7)), .05, .25); add(y, whoosh(.7, 6000, 500), 0, .5); return y
    if kind == "ui_slide2": return whoosh(.8, 300, 3500, .5)
    if kind == "click_heavy": y = click(1300, 280); y = np.pad(y, (0, int(.2*SR))); add(y, impact(110, .25, .05), 0, .6); return y
    if kind == "success2": return seq([880, 1109, 1318, 1760], .055, .6, .2, .4)
    if kind == "x_edu": y = seq([587, 880], .1, .25, .07); add(y, keys(5, .09, 2000, 7000), .5, .5); return y
    if kind == "x_home":
        y = buf(1.2)
        for i in range(3): add(y, impact(100+i*40, .25, .06, .3), .1+i*.13, .6)
        add(y, tone(1480, .4, .12), .8, .5); return y
    if kind == "x_plane": y = whoosh(1.3, 300, 2800, .55); add(y, seq([784, 1046], .22, .4, .12), .85, .45); return y
    if kind == "x_barcode":
        y = buf(1.3)
        for i in range(6): add(y, tone(2480, .06, .05), .1+i*.18, .5)
        return y
    if kind == "x_paper": y = noise(.35, 1500, 7000)*env(len(T(.35)), .1, .2)*.6; y = np.pad(y, (0, int(.9*SR))); add(y, osc(sw(500, 2200, .7), .7)*env(len(T(.7)), .1, .2), .3, .25); return y
    if kind == "x_db":
        y = buf(1.3)
        for i in range(14): add(y, click(900+i*180, 200+i*60), .1+i*.055, .55)
        add(y, impact(90, .3, .07), .95, .6); return y
    if kind == "x_play":
        y = buf(1.4)
        for i, f in enumerate([523, 587, 698, 784, 1046]): add(y, tone(f, .16, .05), .05+i*.27, .7)
        return y
    if kind == "whoosh_big": return whoosh(2.0, 150, 5000, .6)
    if kind == "network": y = data(1.6, 500, 2500, 18); add(y, holo(196, 1.6), 0, .3); return y
    if kind == "power_core": y = impact(48, 1.0, .35); add(y, holo(392, .9), 0, .5); return y
    if kind == "confirm4": y = impact(75, 1.0, .25, .2); add(y, seq([1046, 1568], .08, .7, .22), 0, .6); return y
    if kind == "ui_cta": return seq([659, 831, 988, 1319], .065, .35, .1, .6)
    if kind == "shutdown": y = osc(sw(900, 40, .5), .5)*env(len(T(.5)), .005, .2)*.7; add(y, click(1000, 200), .4); return y
    raise ValueError(kind)

def layer(d, *parts):
    y = buf(d)
    for x, at, g in parts: add(y, x, at, g)
    return y

# переходы: на каждой склейке свой звук
TRANS = {"glitch": lambda: glitch(.4, 410), "whip": lambda: whoosh(.55, 500, 9000, .5),
  "zoom": lambda: layer(.6, (whoosh(.6, 120, 2200, .5), 0, 1), (impact(55, .3, .08), .25, .6)),
  "slice": lambda: whoosh(.45, 8000, 1500, .5), "sweep": lambda: layer(.55, (holo(1100, .55), 0, .5), (whoosh(.55, 1000, 6000), 0, .6)),
  "iris": lambda: layer(.5, (osc(sw(120, 900, .5), .5)*env(len(T(.5)), .2, .2), 0, .4), (whoosh(.5, 300, 4000), 0, 1)),
  "cube": lambda: layer(.5, (servo(.5, 90, 240), 0, .6), (whoosh(.5, 200, 1800), 0, 1)), "glitch2": lambda: glitch(.45, 130),
  "flash": lambda: whoosh(.6, 400, 10000, .45)}

tm = json.load(open("src/timing.json"))
total = sum(s["dur"] for s in tm["scenes"])
L, R = buf(total), buf(total)
start = 0; n = 0
for s in tm["scenes"]:
    items = [(start+c["t"], make(c["s"]), 0.8) for c in s["cues"]]
    if s["transition"] in TRANS: items.append((max(0, start-0.24), TRANS[s["transition"]](), 0.55))
    if s["id"] == "extras":
        for i in range(1, 7):
            items.append((start+i*1.5-0.14, whoosh(.3, 300+i*220, 2500+i*900, .45+i*.04), .45))
    for at, x, g in items:
        x = x/max(1e-6, np.abs(x).max())*g
        pan = 0.5 + 0.22*np.sin(n*2.4); n += 1
        add(L, x, at, np.cos(pan*np.pi/2)); add(R, x, at, np.sin(pan*np.pi/2))
    start += s["dur"]
mix = np.stack([L, R], 1)
mix = np.tanh(mix*1.1)
mix *= 0.89/np.abs(mix).max()
with wave.open("public/sfx.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype(np.int16).tobytes())
print("events", n, "sec", total)

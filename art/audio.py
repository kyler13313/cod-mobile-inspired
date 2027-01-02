"""Every sound of the game, made from noise, sines and filters: no recordings, nothing licensed from elsewhere. The announcer is the Kokoro speech
model (Apache-2.0) behind a radio filter, reading game/data/lines.json.

  /opt/audio/bin/python art/audio.py [name ...] [--sheet out.png]     names may be prefixes: fire_ step_ vo_ mus_ amb_ zed_

Variations are written as name.ogg, name-2.ogg ... and the game picks one at random.
"""
import concurrent.futures as cf
import functools
import json
import os
import subprocess
import sys
import tempfile
import wave
import zlib

import numpy as np
import scipy.signal as ss

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "game", "assets", "audio")
R = np.random.default_rng(0)
SOUNDS = {}  # name -> (function, number of variations, peak in dB, encoder quality)


def sound(n=1, peak=-1.5, q=4, names=None):
    def deco(f):
        for name in names or [f.__name__]:
            SOUNDS[name] = ((lambda k=name: f(k)) if names else f, n, peak, q)
        return f
    return deco


# ---------------------------------------------------------------- building blocks

def T(d):
    return np.arange(int(d * SR)) / SR


def noise(d):
    return R.standard_normal(int(d * SR))


def filt(x, kind, f, o=2):
    return ss.sosfilt(ss.butter(o, f, kind, fs=SR, output="sos"), x)


lp = lambda x, f, o=2: filt(x, "low", f, o)
hp = lambda x, f, o=2: filt(x, "high", f, o)
bp = lambda x, a, b, o=2: filt(x, "band", (a, b), o)


def env(d, tau, attack=0.001):
    t = T(d)
    return np.exp(-t / tau) * np.minimum(t / attack, 1.0)


def dying(x, tau):
    return x * np.exp(-np.arange(len(x)) / SR / tau)


def swell(d, up, down):
    """Rises over `up` seconds and falls over the last `down` seconds."""
    t = T(d)
    return np.sin(np.clip(t / up, 0, 1) * np.pi / 2) ** 2 * np.sin(np.clip((d - t) / down, 0, 1) * np.pi / 2) ** 2


def glide(f0, f1, d, tau):
    """Sine whose pitch falls (or climbs) from f0 to f1."""
    return np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-T(d) / tau)) / SR)


def mix(*layers):
    """Layers are arrays or (array, start in seconds, gain)."""
    layers = [l if isinstance(l, tuple) else (l, 0.0, 1.0) for l in layers]
    out = np.zeros(max(int(s * SR) + len(x) for x, s, _ in layers))
    for x, s, g in layers:
        i = int(s * SR)
        out[i:i + len(x)] += x * g
    return out


def sat(x, k=2.0):
    return np.tanh(x * k) / np.tanh(k)


def modes(d, freqs, tau, gains=None, spread=0.004):
    """Struck object: a handful of ringing partials."""
    t = T(d)
    gains = gains if gains is not None else [1 / (1 + 0.5 * i) for i in range(len(freqs))]
    out = np.zeros_like(t)
    for i, f in enumerate(freqs):
        ta = tau * (freqs[0] / f) ** 0.5 if np.isscalar(tau) else tau[i]
        out += gains[i] * np.sin(2 * np.pi * f * (1 + R.normal() * spread) * t + R.uniform(0, 6.28)) * np.exp(-t / ta)
    return out * np.minimum(t / 0.0006, 1)


def clack(base=1400, n=7, tau=0.02, d=0.16, air=0.6, width=3.2):
    """Small hard parts meeting: latches, bolts, magazines."""
    f = np.sort(base * (1 + R.random(n) * width))
    return modes(d, f, tau, R.uniform(0.4, 1.0, n)) * 0.5 + air * bp(noise(d), base * 0.8, min(base * 5, 16000)) * env(d, tau * 0.35, 0.0003)


def scrape(d, lo, hi, rate=60):
    """Rough sliding contact."""
    grit = np.abs(lp(noise(d), rate)) ** 0.8
    return bp(noise(d), lo, hi) * grit / (grit.max() + 1e-9) * swell(d, d * 0.25, d * 0.4)


def grains(d, n, lo, hi, tau=0.004, shape=None):
    """Crumbling, crunching, rattling: many tiny ticks."""
    out = np.zeros(int(d * SR))
    for s in (R.beta(1.1, 2.4, n) if shape is None else shape(n)) * d * 0.92:
        k = int(s * SR)
        ln = min(len(out) - k, int(tau * 7 * SR))
        f = np.exp(R.uniform(np.log(lo), np.log(hi)))
        tt = np.arange(ln) / SR
        out[k:k + ln] += R.uniform(0.2, 1.0) * np.sin(2 * np.pi * f * tt + R.uniform(0, 6)) * np.exp(-tt / (tau * R.uniform(0.5, 1.5)))
    return out


def space(kind="yard", d=1.0, seed=3):
    """Impulse response of an invented place."""
    r = np.random.default_rng(seed)
    t = T(d)
    taps, tau, bright = dict(yard=([0.031, 0.047, 0.083, 0.121, 0.19, 0.27], d * 0.22, 2600), hall=([0.011, 0.017, 0.029, 0.041, 0.058, 0.077], d * 0.24, 3800), valley=([0.16, 0.31, 0.52, 0.83], d * 0.28, 900), plate=([], d * 0.25, 7000))[kind]
    hi, lo = r.standard_normal(len(t)), r.standard_normal(len(t))
    body = ss.sosfilt(ss.butter(1, bright, "low", fs=SR, output="sos"), hi) * np.exp(-t / (tau * 0.55)) + 1.4 * ss.sosfilt(ss.butter(2, bright * 0.22, "low", fs=SR, output="sos"), lo) * np.exp(-t / tau)
    body *= np.minimum(t / 0.02, 1)
    for i, s in enumerate(taps):
        k = int(s * SR)
        body[k:k + 40] += r.choice([-1, 1]) * 2.2 * 0.72 ** i * np.hanning(40)
    return body / np.sqrt((body ** 2).sum())


def wet(x, kind="yard", d=1.0, amount=0.3, seed=3):
    w = ss.fftconvolve(x, space(kind, d, seed))
    out = w * amount
    out[:len(x)] += x
    return out


# ---------------------------------------------------------------- recordings (art/rec, all CC0, see docs/LICENSES.md)

def rec(name, speed=1.0):
    """A recording, louder parts untouched, played faster (higher, smaller) or slower (deeper, heavier)."""
    x = _rec(name)
    return np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)


@functools.lru_cache(None)
def _rec(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "rec", name + ".mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, "<f4").astype(float)
    x = x[max(0, int(np.argmax(np.abs(x) > 0.02 * np.abs(x).max())) - 20):]
    return x / np.abs(x).max()


def one(pattern, speed=1.0, vary=0.05):
    """Any recording of a family, never at quite the same pitch."""
    names = sorted(f[:-4] for f in os.listdir(os.path.join(HERE, "rec")) if f.startswith(pattern))
    return rec(names[R.integers(len(names))], speed * R.uniform(1 - vary, 1 + vary))


@functools.lru_cache(None)
def reports(n):
    """The single shots inside gunshot-n. 1 unknown, 2 black powder, 3 .22 magnum, 4 .22 pistol."""
    x = _rec(f"gunshot-{n}")
    loud = np.flatnonzero(np.abs(x) > 0.3)
    at = [k for i, k in enumerate(loud) if i == 0 or k - loud[i - 1] > 0.12 * SR] + [len(x)]
    cut = [x[max(a - 40, 0):max(b - 400, a + 1)][:SR] for a, b in zip(at, at[1:])]
    out = []
    for c in cut:
        if len(c) > 0.12 * SR:
            c = c / np.abs(c).max()
            k = int(0.05 * SR)
            c[-k:] *= np.linspace(1, 0, k)
            out.append(c)
    return out


def report(ns, speed):
    c = [x for n in ns for x in reports(n)]
    x = c[R.integers(len(c))]
    return np.interp(np.arange(0, len(x) - 1, speed * R.uniform(0.96, 1.04)), np.arange(len(x)), x)


def part(x, a, b):
    """Seconds a to b of x, with soft ends."""
    x = x[int(a * SR):int(b * SR)].copy()
    k = min(int(0.006 * SR), len(x) // 2)
    x[:k] *= np.linspace(0, 1, k)
    x[-k:] *= np.linspace(1, 0, k)
    return x


# ---------------------------------------------------------------- weapons

def shot(crack=0.8, body=0.42, weight=0.9, sub=(125, 48), push=0.6, tail=0.35, length=1.2, bite=2.4, mech=0.12, late=0.05):
    """A real crack, the same kind of shot slowed down as its body, a short push in the chest, the action, and the place answering."""
    c = report((1, 3, 4), crack)
    b = lp(report((1, 2), body), 2600)
    k = glide(*sub, 0.22, 0.022) * env(0.22, 0.045, 0.0015)
    dry = hp(sat(mix(c, b * weight, k * push), bite), 34)
    far = ss.fftconvolve(mix(c, b * weight), space("yard", length, int(R.integers(99)))) * tail
    out = mix(dry, (far, 0.006, 1.0))
    if mech:
        out = mix(out, (rec("reload-3", R.uniform(1.1, 1.3)), late, mech))
    return out


@sound(6, -1.0, names=["fire_rifle", "fire_rifle_heavy", "fire_smg", "fire_pdw", "fire_shotgun", "fire_sniper", "fire_marksman", "fire_lmg", "fire_pistol", "fire_revolver"])
def fire(n):
    return shot(**{
        "fire_rifle": dict(crack=0.78, body=0.42),
        "fire_rifle_heavy": dict(crack=0.66, body=0.35, weight=1.1, sub=(112, 44), push=0.75, tail=0.40, length=1.3),
        "fire_smg": dict(crack=0.95, body=0.56, weight=0.75, sub=(150, 60), push=0.45, tail=0.26, length=0.9, late=0.04),
        "fire_pdw": dict(crack=1.06, body=0.64, weight=0.65, sub=(170, 70), push=0.38, tail=0.24, length=0.8, late=0.038),
        "fire_shotgun": dict(crack=0.50, body=0.27, weight=1.4, sub=(95, 36), push=1.0, tail=0.50, length=1.6, bite=3.0, mech=0),
        "fire_sniper": dict(crack=0.58, body=0.28, weight=1.3, sub=(100, 34), push=1.0, tail=0.70, length=2.3, bite=3.0, mech=0),
        "fire_marksman": dict(crack=0.62, body=0.33, weight=1.15, sub=(108, 40), push=0.85, tail=0.50, length=1.7, bite=2.7),
        "fire_lmg": dict(crack=0.68, body=0.38, weight=1.2, sub=(105, 42), push=0.8, tail=0.36, length=1.2, bite=2.7, mech=0.18),
        "fire_pistol": dict(crack=0.90, body=0.50, weight=0.8, sub=(140, 56), push=0.5, tail=0.30, length=1.0, late=0.045),
        "fire_revolver": dict(crack=0.60, body=0.33, weight=1.25, sub=(104, 40), push=0.9, tail=0.48, length=1.5, bite=2.8, mech=0),
    }[n])


@sound(5, -7.0)
def fire_silent():
    puff = bp(report((1, 2), 0.62), 260, 2400)[:int(0.3 * SR)]
    puff = dying(puff / np.abs(puff).max(), 0.05)
    return mix(sat(puff, 1.6), (rec("reload-3", R.uniform(1.0, 1.2)), 0.012, 0.35))


@sound(2, -1.0)
def fire_launcher():
    d = 1.5
    jet = bp(noise(d), 220, 3200) * env(d, 0.34, 0.012) * (1 + 0.5 * lp(noise(d), 40) * 6)
    return wet(mix(shot(0.45, 0.25, 1.4, (100, 34), 1.0, 0.3, 1.0, 2.6, 0), (jet, 0.01, 0.5)), "yard", 1.2, 0.25)


@sound(2, -1.5)
def fire_nullarc():
    d = 1.1
    t = T(d)
    car = 90 + 1900 * np.exp(-t / 0.07)
    fm = np.sin(2 * np.pi * np.cumsum(car) / SR + 5.5 * np.exp(-t / 0.16) * np.sin(2 * np.pi * 173 * t))
    crackle = grains(d, 90, 2200, 9500, 0.0022)
    hum = np.sin(2 * np.pi * 58 * t) * env(d, 0.3, 0.004) + 0.5 * np.sin(2 * np.pi * 116.5 * t) * env(d, 0.22)
    return wet(sat(mix(fm * env(d, 0.15, 0.001), crackle * 0.5, hum * 0.9, bp(noise(d), 900, 6500) * env(d, 0.03) * 0.8), 1.8), "hall", 1.1, 0.35)


@sound(5, -7.0)
def fire_far():
    """A street or a ridge away: the crack is gone, the boom and its echoes arrive."""
    x = lp(mix(report((1, 2), 0.55), (report((2,), 0.34), 0.0, 1.2)), 1100)
    return lp(wet(x, "valley", 1.9, 0.9, int(R.integers(50))), 1700)[:int(2.1 * SR)] * np.pad(np.ones(int(1.5 * SR)), (0, int(0.6 * SR)), "linear_ramp")[:int(2.1 * SR)]


# Three recorded reloads, taken apart: a slide racked (1), a magazine seated (2), a clip (3), a pump worked (4).
v = lambda a=0.05: R.uniform(1 - a, 1 + a)


@sound(4, -6.0)
def mag_out():
    return mix((rec("reload-3", 0.85 * v()), 0, 0.7), (part(rec("reload-4", 1.15 * v()), 0, 0.14), 0.07, 0.7))


@sound(4, -4.0)
def mag_in():
    return mix((part(rec("reload-2", v()), 0.88, 1.34), 0, 1.0), (one("impactSoft_medium", 1.3), 0.14, 0.35))


@sound(4, -4.0)
def bolt():
    return rec("reload-4", 1.12 * v())


@sound(4, -3.5)
def pump():
    return mix(rec("reload-1", 0.92 * v()), (rec("reload-4", 0.85 * v()), 0.0, 0.5))


@sound(5, -7.0)
def shell_in():
    return mix((rec("reload-3", 0.95 * v(0.08)), 0, 1.0), (one("impactGeneric_light", 1.2), 0.03, 0.25))


@sound(4, -9.0, names=["raise", "swap"])
def lift(n):
    cloth = bp(noise(0.3), 300, 2600) * np.abs(lp(noise(0.3), 24)) * swell(0.3, 0.07, 0.15) * 7
    return mix((cloth, 0, 0.9), (rec("reload-3", (1.0 if n == "raise" else 0.8) * v()), 0.11 if n == "raise" else 0.05, 0.5))


@sound(1, -8.0)
def dry():
    return mix((clack(2300, 6, 0.009, 0.08, 0.8), 0, 1.0), (clack(1500, 5, 0.012, 0.1), 0.018, 0.4))


@sound(1, -8.0)
def pin():
    return mix((clack(2600, 6, 0.02, 0.14), 0, 0.6), (modes(0.5, [3900, 5230, 7100], 0.12), 0.05, 0.35), (clack(3100, 5, 0.01, 0.1), 0.16, 0.5))


# ---------------------------------------------------------------- impacts

debris = lambda lo, hi, g: (grains(0.35, 26, lo, hi, 0.003), 0.02, g)


@sound(6, -3.0)
def hit_concrete():
    return mix(one("impactMining", 1.15, 0.12), (hp(one("impactGeneric_light", 1.3), 1200), 0, 0.5), debris(1200, 6000, 0.16))


@sound(6, -4.0)
def hit_metal():
    p = one("impactPlate_medium", 1.3, 0.12)[:int(0.3 * SR)]
    return mix(dying(p, 0.06), (hp(noise(0.03), 2500) * env(0.03, 0.003, 0.0002), 0, 0.5), (one("impactMining", 1.3), 0, 0.5))


@sound(6, -4.0)
def hit_wood():
    return mix(one("impactPlank_medium", 1.15, 0.12), (one("twig_snap", 1.3, 0.15)[:int(0.2 * SR)], 0, 0.45))


@sound(6, -4.0)
def hit_glass():
    return mix(one("impactGlass_medium", 1.1, 0.12), debris(3000, 9000, 0.14))


@sound(4, -2.0)
def shatter():
    """A window gives way: crack, the sheet bursting, big pieces landing, then small ones ringing out on the floor."""
    d = 2.3
    ping = lambda lo, hi, tau: modes(0.5, [R.uniform(lo, hi)], tau, [1])
    out = mix(hp(noise(0.5), 1500) * env(0.5, 0.035, 0.0003) * 1.5, bp(noise(0.3), 300, 1400) * env(0.3, 0.02, 0.0004) * 1.2, (hp(noise(0.9), 2400) * env(0.9, 0.16, 0.01) * 0.55, 0.02, 1.0), (grains(d, 620, 2600, 12000, 0.004, lambda k: R.beta(1.2, 3.4, k)), 0.0, 0.8))
    for t0, g in zip(R.uniform(0.02, 0.5, 26), R.uniform(0.10, 0.32, 26)):
        out = mix(out, (ping(1900, 7600, R.uniform(0.02, 0.09)), t0, g))
    for t0 in R.uniform(0.42, 0.85, 8):  # slabs reach the floor and break again
        out = mix(out, (mix(hp(noise(0.25), 1900) * env(0.25, 0.018, 0.0004), ping(1300, 3600, 0.05) * 0.6), t0, R.uniform(0.25, 0.6)))
    for t0, g in zip(0.5 + 1.5 * R.beta(1.3, 2.4, 40), R.uniform(0.04, 0.18, 40)):
        out = mix(out, (ping(3200, 10500, R.uniform(0.02, 0.12)), t0, g))
    return out


@sound(6, -5.0)
def hit_flesh():
    return mix(one("impactPunch_medium", 1.1, 0.1), (one("squish", 1.3, 0.15)[:int(0.16 * SR)], 0.004, 0.45))


@sound(6, -5.0)
def hit_dirt():
    return mix(one("impactSoft_heavy", 1.2, 0.1), (one("footstep_grass", 1.1, 0.1), 0, 0.7), debris(500, 3000, 0.12))


@sound(6, -6.0)
def hit_snow():
    return mix(one("impactSoft_heavy", 1.1, 0.1), (one("footstep_snow", 1.15, 0.1), 0, 0.8))


@sound(3, -5.0)
def hit_water():
    d = 0.6
    drops = np.zeros(int(d * SR))
    for f, s in zip(R.uniform(500, 1500, 9), R.uniform(0.03, 0.42, 9)):
        drops = mix(drops, (glide(f, f * 1.9, 0.07, 0.03) * env(0.07, 0.014), s, 0.35))
    return mix(bp(noise(d), 500, 6500) * env(d, 0.07, 0.006), drops, lp(noise(d), 300) * env(d, 0.05) * 0.8)


# ---------------------------------------------------------------- moving about

@sound(8, -6.0, names=["step_concrete", "step_metal", "step_wood", "step_dirt", "step_snow", "step_water"])
def step(n):
    """Recorded boots and shoes; the ground decides what is laid over them."""
    boot = one("footstep0", 0.92, 0.07)
    gear = (one("footstep_carpet", 1.1, 0.1), 0.05, 0.16)
    s = n[5:]
    if s == "concrete":
        return mix(boot, (one("footstep_concrete", 1.0, 0.08), 0, 0.5), gear)
    if s == "metal":
        ring = lp(one("impactPlate_light", 0.8, 0.1), 2600)[:int(0.3 * SR)]
        return mix(boot, (dying(ring, 0.07), 0, 0.55), (lp(one("impactMetal_light", 0.6), 1800)[:int(0.15 * SR)], 0.07, 0.15), gear)
    if s == "wood":
        return mix((one("footstep_wood", 0.95, 0.07), 0, 1.0), (boot, 0, 0.4), gear)
    if s == "dirt":
        return mix((one("footstep_grass", 0.92, 0.08), 0, 1.0), (lp(boot, 900), 0, 0.5), gear)
    if s == "snow":
        return mix((one("footstep_snow", 0.95, 0.07), 0, 1.0), (lp(boot, 500), 0, 0.3), gear)
    sp = one("splash", 1.2, 0.1)[:int(0.35 * SR)]
    return mix(dying(sp, 0.12), (lp(boot, 1400), 0, 0.5))


@sound(5, -4.0)
def land():
    return mix(one("impactSoft_heavy", 0.85, 0.08), (one("footstep0", 0.8), 0, 0.9), (one("footstep_concrete", 0.85), 0.035, 0.6), (one("footstep_carpet", 0.9), 0.05, 0.3))


@sound(2, -7.0)
def slide():
    return mix(scrape(0.75, 350, 2600, 45) * 1.2, (lp(noise(0.3), 200) * env(0.3, 0.05), 0, 1.0), (scrape(0.6, 1500, 6500, 70), 0.04, 0.35))


@sound(2, -5.0)
def roll():
    """Shoulder, back and boots on the floor, with the kit rattling along."""
    d = 0.75
    thud = lambda f, tau: mix(lp(noise(0.3), f) * env(0.3, tau, 0.003) * 2.2, glide(105, 50, 0.3, 0.03) * env(0.3, 0.05))
    return mix((thud(190, 0.05), 0.0, 1.0), (thud(150, 0.06), 0.17, 0.7), (thud(230, 0.035), 0.50, 0.9), (scrape(0.6, 300, 2300, 40), 0.03, 0.9), (clack(1200, 6, 0.014, 0.14), 0.10, 0.25), (clack(900, 6, 0.016, 0.14), 0.33, 0.22), (bp(noise(0.25), 900, 4200) * env(0.25, 0.015), 0.50, 0.45), (np.zeros(int(d * SR)), 0.0, 1.0))


@sound(2, -10.0)
def paper():
    d = 0.5
    rustle = bp(noise(d), 1800, 9000) * np.abs(lp(noise(d), 26)) ** 1.3 * swell(d, 0.05, 0.3)
    return mix(rustle / (np.abs(rustle).max() + 1e-9), (grains(d, 40, 2500, 9000, 0.0016), 0.02, 0.3))


@sound(1, -9.0)
def prone():
    return mix((lp(noise(0.3), 190) * env(0.3, 0.05, 0.004), 0.16, 1.6), (bp(noise(0.5), 300, 2400) * swell(0.5, 0.15, 0.25), 0, 0.45), (lp(noise(0.25), 230) * env(0.25, 0.04, 0.004), 0.31, 1.1))


@sound(2, -10.0)
def jump():
    return mix((bp(noise(0.28), 350, 2400) * swell(0.28, 0.05, 0.18), 0, 0.5), (lp(noise(0.15), 240) * env(0.15, 0.025, 0.002), 0, 1.2))


@sound(1, -8.0)
def mantle():
    return mix((lp(noise(0.2), 320) * env(0.2, 0.03, 0.002), 0, 1.3), (bp(noise(0.7), 300, 2300) * swell(0.7, 0.12, 0.4), 0.05, 0.5), (clack(1000, 6, 0.016, 0.14), 0.24, 0.25), (lp(noise(0.25), 210) * env(0.25, 0.045, 0.003), 0.52, 1.5))


# ---------------------------------------------------------------- the player's body

@sound(3, -6.0)
def hurt():
    d = 0.3
    return mix(lp(noise(d), 520) * env(d, 0.028) * 1.7, glide(160, 58, d, 0.03) * env(d, 0.07) * 1.2, bp(noise(d), 1000, 3000) * env(d, 0.012) * 0.6)


@sound(2, -5.0)
def death():
    d = 0.9
    return mix(voice(0.5, lambda t: 128 - 60 * t, [(560, 90, 1), (1050, 120, 0.6), (2400, 200, 0.25)], 0.35, 0.6) * swell(0.5, 0.03, 0.35), (lp(noise(d), 180) * env(d, 0.06, 0.003), 0.42, 2.6), (clack(900, 7, 0.02, 0.2), 0.46, 0.35))


@sound(2, -4.0)
def knife_hit():
    d = 0.3
    return mix(hp(noise(d), 2500) * env(d, 0.008) * 0.6, lp(noise(d), 700) * env(d, 0.03) * 1.7, (bp(noise(d), 900, 3200) * np.abs(lp(noise(d), 120)) * env(d, 0.05) * 7, 0.01, 1.0))


@sound(3, -10.0)
def swing():
    d = 0.26
    n = noise(d)
    return sum(bp(n, f * 0.75, f * 1.3) * np.exp(-((T(d) - c) / 0.03) ** 2) for f, c in ((700, 0.06), (1200, 0.095), (1900, 0.125), (1300, 0.155), (800, 0.18)))


@sound(1, -8.0)
def ring():
    d = 3.0
    t = T(d)
    return (np.sin(2 * np.pi * 3420 * t) + 0.4 * np.sin(2 * np.pi * 3451 * t) + 0.15 * np.sin(2 * np.pi * 6890 * t)) * np.exp(-t / 1.0) * np.minimum(t / 0.02, 1) + lp(noise(d), 300) * env(d, 0.4) * 1.2


@sound(4, -7.0)
def whiz():
    d = 0.22
    t = T(d)
    f = 2600 - 1500 * np.clip((t - 0.05) / 0.06, 0, 1)
    tone = np.sin(2 * np.pi * np.cumsum(f * R.uniform(0.85, 1.15)) / SR) * 0.15 + bp(noise(d), 1500, 7500) * 0.9
    return mix(tone * np.exp(-((t - 0.07) / 0.022) ** 2), (hp(noise(0.03), 2500) * env(0.03, 0.002, 0.0002), 0.05, 0.9))


@sound(1, -6.0)
def heartbeat():
    b = lambda f: glide(f, 38, 0.3, 0.03) * env(0.3, 0.07, 0.006) + lp(noise(0.3), 110) * env(0.3, 0.04, 0.004) * 1.4
    return mix((b(78), 0, 1.0), (b(66), 0.26, 0.7))


# ---------------------------------------------------------------- explosives and equipment

@sound(3, -0.5, 5)
def boom():
    d = 1.0
    k = glide(120, 27, d, 0.09) * env(d, 0.34, 0.002) * 1.7
    body = lp(noise(d), 900) * env(d, 0.16, 0.001) * 2.0
    x = sat(mix(k, body, bp(noise(d), 700, 7000) * env(d, 0.035, 0.0004) * 1.2), 3.2)
    return wet(mix(x, (grains(1.3, 90, 500, 5000, 0.005), 0.18, 0.18)), "yard", 2.0, 0.55, int(R.integers(60)))


@sound(2, -4.0)
def boom_far():
    d = 1.4
    return lp(wet(mix(glide(90, 28, d, 0.1) * env(d, 0.4, 0.01) * 1.5, lp(noise(d), 380) * env(d, 0.3, 0.008) * 1.8), "valley", 2.6, 1.0, int(R.integers(60))), 700)


@sound(1, -5.0)
def smoke_pop():
    d = 2.2
    return mix(shot(0.8, 0.5, 0.6, (160, 60), 0.3, 0.1, 0.6, 1.8, 0)[:int(0.6 * SR)] * 0.7, (bp(noise(d), 900, 6500) * swell(d, 0.10, 1.7), 0.03, 0.35))


@sound(1, -0.5)
def flashbang():
    d = 1.0
    return wet(sat(mix(bp(noise(d), 900, 12000) * env(d, 0.03, 0.0002) * 1.6, glide(300, 60, d, 0.03) * env(d, 0.1), lp(noise(d), 1400) * env(d, 0.08)), 3.0), "yard", 1.6, 0.5)


@sound(2, -4.0)
def arc():
    d = 0.9
    t = T(d)
    z = np.sign(np.sin(2 * np.pi * 120 * t + 2.2 * lp(noise(d), 60) * 8)) * bp(noise(d), 1400, 9000)
    return wet(mix(z * env(d, 0.16, 0.001), grains(d, 110, 2000, 10000, 0.002) * 0.6, glide(900, 90, d, 0.05) * env(d, 0.12) * 0.8), "hall", 1.0, 0.3)


@sound(2, -3.0)
def burst():
    d = 0.8
    return mix(lp(noise(d), 620) * env(d, 0.09, 0.002) * 2.0, glide(150, 42, d, 0.05) * env(d, 0.13) * 1.1, (bp(noise(d), 700, 3600) * np.abs(lp(noise(d), 90)) * env(d, 0.22) * 8, 0.02, 0.8), (grains(0.7, 36, 400, 1500, 0.01), 0.08, 0.3))


@sound(1, -7.0)
def beep():
    d = 0.14
    return (np.sin(2 * np.pi * 1975 * T(d)) + 0.25 * np.sin(2 * np.pi * 3950 * T(d))) * swell(d, 0.004, 0.05)


@sound(2, -11.0)
def throw():
    return mix((swing(), 0.02, 1.0), (bp(noise(0.3), 300, 2200) * swell(0.3, 0.06, 0.2), 0, 0.35))


@sound(5, -6.0)
def clink():
    return mix(dying(one("impactTin_medium", 1.2, 0.1), 0.07), (one("impactGeneric_light"), 0, 0.5))


# ---------------------------------------------------------------- the facility

@sound(1, -4.0, 5)
def door():
    d = 2.1
    t = T(d)
    motor = sat(np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, 0.25, 1.7, 2.1], [30, 74, 78, 40])) / SR), 4) * 0.5 + bp(noise(d), 150, 900) * 0.45
    rattle = np.zeros(len(t))
    for s in np.arange(0.22, 1.72, 0.083):
        rattle = mix(rattle, (clack(R.uniform(500, 900), 7, 0.02, 0.16), s + R.normal() * 0.008, R.uniform(0.25, 0.5)))
    slam_ = mix(modes(0.9, [88, 141, 233, 367, 610], 0.16), lp(noise(0.9), 300) * env(0.9, 0.05) * 1.5)
    return wet(mix((clack(600, 9, 0.04, 0.3, 0.9), 0, 1.0), (slam_, 0.02, 0.5), motor * swell(d, 0.2, 0.4) * 0.7, rattle[:int(2.0 * SR)], (slam_, 1.72, 1.0)), "hall", 1.6, 0.35)


@sound(1, -3.0, 5)
def power():
    d = 3.2
    t = T(d)
    f = np.interp(t, [0, 0.5, 2.2, 3.2], [12, 30, 60, 60])
    hum = sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR) / k for k in (1, 2, 3, 4, 6, 8)) * swell(d, 1.6, 0.9)
    relay = lambda g: mix(clack(700, 9, 0.035, 0.3, 1.0), modes(0.3, [120, 196, 331], 0.08)) * g
    return wet(mix((relay(1.2), 0, 1.0), sat(hum, 1.5) * 0.6, (relay(0.7), 0.62, 1.0), (relay(0.9), 1.15, 1.0), (relay(0.8), 1.5, 1.0), (bp(noise(d), 300, 2500) * swell(d, 2.0, 0.9), 0, 0.12)), "hall", 2.2, 0.5)


def bell(f, d=1.6, tau=0.5, bright=1.0):
    t = T(d)
    return sum(g * np.sin(2 * np.pi * f * r * t) * np.exp(-t / (tau / r ** 0.6)) for r, g in ((1, 1), (2.0, 0.45 * bright), (2.99, 0.22 * bright), (4.1, 0.12 * bright), (5.43, 0.07 * bright))) * np.minimum(t / 0.002, 1)


@sound(1, -5.0, 5)
def box():
    """Latch, hinges, and a music box that is not quite in tune."""
    out = mix((clack(800, 8, 0.03, 0.25, 0.9), 0, 0.8), (scrape(0.6, 250, 1500, 30), 0.06, 0.35))
    for i, f in enumerate((587.3, 698.5, 880.0, 830.6, 698.5, 1108.7, 1174.7, 880.0, 1396.9, 1318.5, 1108.7, 1174.7)):
        out = mix(out, (bell(f * (1 + R.normal() * 0.004), 1.4, 0.35), 0.35 + i * 0.245, 0.34))
    return wet(out, "plate", 2.2, 0.55)


@sound(1, -6.0)
def core():
    return wet(mix((clack(1500, 7, 0.02, 0.2), 0, 0.5), (bell(440, 1.2, 0.3), 0.03, 0.5), (bell(659.3, 1.2, 0.3), 0.12, 0.5), (bell(987.8, 1.4, 0.4), 0.21, 0.5)), "plate", 1.6, 0.45)


@sound(2, -8.0)
def soul():
    d = 1.1
    t = T(d)
    g = np.sin(2 * np.pi * np.cumsum(260 + 520 * (t / d) ** 2 + 9 * np.sin(2 * np.pi * 7 * t)) / SR)
    return wet(mix(g * swell(d, 0.3, 0.4) * 0.4, bp(noise(d), 700, 3800) * swell(d, 0.4, 0.5) * 0.35), "plate", 1.8, 0.7)


@sound(1, -5.0)
def drop():
    return wet(mix(*[(bell(f, 1.3, 0.35), i * 0.06, 0.4) for i, f in enumerate((523.3, 784.0, 1046.5, 1568.0))], (bp(noise(0.5), 2000, 9000) * swell(0.5, 0.1, 0.35), 0, 0.12)), "plate", 1.8, 0.5)


@sound(2, -1.0)
def slam():
    d = 0.9
    return wet(mix(sat(mix(glide(105, 30, d, 0.06) * env(d, 0.24, 0.002) * 1.8, lp(noise(d), 480) * env(d, 0.09) * 2.0), 2.6), (grains(0.9, 80, 500, 4000, 0.005), 0.05, 0.3)), "hall", 1.6, 0.4)


# ---------------------------------------------------------------- throats

def voice(d, f0, formants, growl=0.5, breath=0.3, rate=31.0, sub=0.5):
    """Vocal cords and a mouth. f0: pitch over time. formants: (frequency or function of time, width, gain). growl: how torn the cords are."""
    t = T(d)
    wob = lp(noise(d), 18)
    wob /= np.abs(wob).max() + 1e-9
    f = np.maximum(np.asarray(f0(t), float) * np.ones_like(t) * (1 + 0.09 * wob), 20)
    ph = np.cumsum(f) / SR
    src = 1.0 - 2.0 * (ph % 1.0) ** 0.6 + sub * (1.0 - 2.0 * ((ph / 2) % 1.0))
    torn = 1 - growl * (0.5 + 0.5 * np.sin(2 * np.pi * (rate * t + 2.0 * wob)))
    src = src * torn + breath * noise(d) * (0.5 + 0.5 * torn)
    out = np.zeros_like(t)
    hop = 1024
    for fr, w, g in formants:
        if not callable(fr):
            out += g * bp(src, max(fr - w, 40), fr + w, 1)
            continue
        for k in range(0, len(t) + hop, hop):  # short overlapping pieces, each with the mouth in its place
            a, b = max(k - hop, 0), min(k + hop, len(t))
            if b - a < 64:
                continue
            c = float(fr(t[min(k, len(t) - 1)]))
            a0 = max(a - hop, 0)
            seg = bp(src[a0:b], max(c - w, 40), c + w, 1)[a - a0:]
            win = np.interp(np.arange(a, b), [k - hop, k, k + hop], [0, 1, 0])
            out[a:b] += g * seg * win
    return sat(out / (np.abs(out).max() + 1e-9), 1.8)


@sound(5, -6.0)
def zed_idle():
    d = R.uniform(1.1, 1.9)
    p, a = R.uniform(68, 96), R.uniform(0.6, 1.0)
    v = voice(d, lambda t: p * (1 + 0.25 * np.sin(np.pi * t / d * a)), [(lambda s: 420 + 260 * np.sin(np.pi * s / d), 110, 1.0), (lambda s: 980 + 300 * np.sin(np.pi * s / d * a), 150, 0.6), (2450, 260, 0.22)], R.uniform(0.5, 0.85), 0.4, R.uniform(22, 34))
    return v * swell(d, d * 0.25, d * 0.5)


@sound(4, -4.0)
def zed_run():
    d = R.uniform(0.7, 1.05)
    p = R.uniform(110, 150)
    v = voice(d, lambda t: p * (1.25 - 0.5 * t / d), [(lambda s: 720 - 260 * s / d, 130, 1.0), (lambda s: 1450 - 400 * s / d, 180, 0.7), (2900, 300, 0.35)], 0.75, 0.5, R.uniform(32, 46))
    return v * swell(d, 0.05, d * 0.5)


@sound(4, -5.0)
def zed_die():
    d = R.uniform(0.9, 1.3)
    p = R.uniform(120, 160)
    v = voice(d, lambda t: p * np.exp(-1.3 * t / d), [(lambda s: 640 - 330 * s / d, 120, 1.0), (lambda s: 1150 - 380 * s / d, 150, 0.55), (2500, 260, 0.2)], 0.8, 0.55, 27)
    return mix(v * swell(d, 0.03, d * 0.7), (bp(noise(0.5), 400, 1800) * np.abs(lp(noise(0.5), 40)) * swell(0.5, 0.1, 0.35) * 5, d * 0.45, 0.35))


@sound(2, -1.5, 5)
def zed_scream():
    d = 1.7
    v = voice(d, lambda t: np.interp(t, [0, 0.25, 1.1, 1.7], [330, 640, 590, 300]), [(lambda s: 950 + 250 * np.sin(np.pi * s / d), 200, 1.0), (1900, 260, 0.9), (3300, 420, 0.7)], 0.6, 0.45, 58, 0.35)
    w = voice(d, lambda t: np.interp(t, [0, 0.3, 1.2, 1.7], [165, 318, 290, 140]), [(800, 180, 1.0), (1500, 220, 0.6)], 0.8, 0.5, 40)
    return wet((v + 0.6 * w) * swell(d, 0.08, 0.5), "hall", 1.8, 0.45)


@sound(2, -1.0, 5)
def zed_roar():
    d = 2.0
    v = voice(d, lambda t: np.interp(t, [0, 0.35, 1.3, 2.0], [46, 82, 72, 38]), [(lambda s: 330 + 300 * np.sin(np.pi * s / d), 120, 1.0), (lambda s: 820 + 420 * np.sin(np.pi * s / d), 170, 0.7), (2100, 300, 0.3)], 0.8, 0.5, 24, 0.9)
    return wet(mix(v * swell(d, 0.12, 0.7), (lp(noise(d), 130) * swell(d, 0.2, 0.9), 0, 1.2)), "hall", 2.0, 0.5)


# ---------------------------------------------------------------- interface

@sound(1, -12.0)
def ui_tap():
    return mix(modes(0.06, [1700, 2900], 0.008) * 0.6, lp(noise(0.04), 900) * env(0.04, 0.005) * 0.8)


@sound(1, -10.0)
def ui_ok():
    return wet(mix((modes(0.09, [880, 1760, 2640], 0.016), 0, 0.5), (lp(noise(0.06), 500) * env(0.06, 0.010), 0, 1.0), (bell(1318.5, 0.5, 0.09, 0.5), 0.055, 0.30)), "plate", 0.7, 0.18)


@sound(1, -12.0)
def ui_no():
    b = sat(np.sin(2 * np.pi * 146.8 * T(0.09)), 2.5) * swell(0.09, 0.005, 0.04)
    return lp(mix((b, 0, 0.8), (b, 0.12, 0.8)), 1400)


@sound(4, -11.0)
def mark():
    """Hits are felt, not rung: dry knocks without a note."""
    return mix(one("impactSoft_medium", 1.9, 0.06)[:int(0.07 * SR)], (hp(noise(0.02), 2500) * env(0.02, 0.003, 0.0003), 0, 0.5))


@sound(4, -8.0)
def mark_head():
    return mix(one("impactPunch_medium", 1.5, 0.06)[:int(0.14 * SR)], (one("twig_snap", 1.5, 0.08)[:int(0.08 * SR)], 0, 0.8))


@sound(4, -6.0)
def mark_kill():
    return mix(one("impactPunch_heavy", 1.0, 0.05), (one("impactSoft_heavy", 1.1), 0.05, 0.7), (one("twig_snap", 1.2)[:int(0.1 * SR)], 0.0, 0.4))


@sound(1, -11.0)
def count():
    return np.sin(2 * np.pi * 740 * T(0.11)) * swell(0.11, 0.004, 0.06) + 0.2 * np.sin(2 * np.pi * 1480 * T(0.11)) * swell(0.11, 0.004, 0.08)


@sound(1, -9.0)
def award():
    return wet(mix((bell(587.3, 1.0, 0.22), 0, 0.5), (bell(880, 1.1, 0.26), 0.09, 0.5), (bell(1174.7, 1.3, 0.35), 0.18, 0.5)), "plate", 1.5, 0.35)


# ---------------------------------------------------------------- loops: everything is mixed onto a ring, so the end runs into the beginning

class Loop:
    def __init__(s, d, ch=2):
        s.d, s.n = d, int(d * SR)
        s.x = np.zeros((s.n, ch))

    def put(s, x, at=0.0, gain=1.0, pan=0.0):
        """pan -1 left ... 1 right. What runs past the end comes back at the start."""
        g = gain * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414
        i = (int(at * SR) + np.arange(len(x))) % s.n
        for c in range(2):
            np.add.at(s.x[:, c], i, x * g[c])

    def colour(s, shape, gain=1.0, wobble=None):
        """Endless noise with a given spectrum; wobble: loudness over time, as a list of (cycles per loop, depth)."""
        f = np.fft.rfftfreq(s.n, 1 / SR)
        for c in range(2):
            a = np.fft.irfft(shape(np.maximum(f, 1.0)) * np.exp(1j * R.uniform(0, 2 * np.pi, len(f))), s.n)
            a /= a.std()
            if wobble:
                t = np.arange(s.n) / s.n
                w = sum(k[1] * np.sin(2 * np.pi * (k[0] * t + R.random() * 0.15 + i * 0.37)) for i, k in enumerate(wobble))
                a *= np.clip(1 + w, 0.05, None)
            s.x[:, c] += a * gain

    def hall(s, d=3.0, amount=0.4, kind="plate"):
        for c in range(2):
            ir = np.zeros(s.n)
            h = space(kind, d, 11 + c)
            ir[:len(h)] = h
            s.x[:, c] += np.fft.irfft(np.fft.rfft(s.x[:, c]) * np.fft.rfft(ir), s.n) * amount


band = lambda lo, hi, k=1.0: (lambda f: 1 / (1 + (lo / f) ** 4) / (1 + (f / hi) ** 4) * f ** (-0.5 * k))


def hum(l, f, gain, parts=(1, 0.5, 0.3, 0.15)):
    t = np.arange(l.n) / SR
    for i, g in enumerate(parts):
        fr = round(f * (i + 1) * l.d) / l.d  # a whole number of waves, so that the loop has no seam
        l.x += (np.sin(2 * np.pi * fr * t + i) * g * gain)[:, None]


@sound(1, -9.0, 3)
def amb_port():
    l = Loop(36)
    l.colour(band(60, 420), 0.10, [(3, 0.3), (7, 0.25)])
    l.colour(band(350, 1900, 1.4), 0.035, [(9, 0.5), (13, 0.4)])  # water against the quay
    l.colour(band(1800, 7000, 1.2), 0.008, [(5, 0.4)])  # drizzle
    hum(l, 50, 0.010)
    horn = sat(sum(np.sin(2 * np.pi * f * T(3.4)) * g for f, g in ((92.5, 1), (116.5, 0.8), (185, 0.4), (277, 0.2))), 1.4) * swell(3.4, 0.5, 1.1)
    l.put(lp(wet(horn, "valley", 3.0, 1.0), 420), 21.0, 0.045, -0.5)
    for s, p, b in ((4.2, 0.6, 320), (13.6, -0.7, 250), (29.5, 0.3, 410)):
        l.put(lp(wet(modes(1.6, [b, b * 1.47, b * 2.3, b * 3.6], 0.35), "valley", 2.4, 1.0), 1500), s, 0.030, p)
    for s in (8.0, 10.7, 26.2, 28.9):
        l.put(lp(bell(1046, 2.6, 0.9), 2600), s, 0.010, 0.8)
    return l.x


@sound(1, -9.0, 3)
def amb_facility():
    l = Loop(38)
    l.colour(band(45, 260), 0.11, [(2, 0.2), (5, 0.15)])
    l.colour(band(300, 1500, 1.3), 0.018, [(3, 0.35), (11, 0.15)])
    hum(l, 60, 0.020, (1, 0.7, 0.25, 0.3, 0.1, 0.12))
    for s, p in ((3.1, 0.5), (6.9, -0.6), (11.2, 0.2), (17.8, 0.7), (18.5, 0.66), (24.4, -0.3), (30.9, -0.7), (35.2, 0.1)):  # dripping water
        f = R.uniform(900, 1700)
        l.put(wet(glide(f, f * 1.7, 0.09, 0.03) * env(0.09, 0.016), "hall", 2.4, 1.6), s, 0.030, p)
    for s, p in ((8.5, -0.5), (27.0, 0.4)):  # the building settles
        g = voice(3.0, lambda t: 38 + 9 * np.sin(np.pi * t / 3), [(150, 40, 1), (310, 60, 0.6), (620, 80, 0.25)], 0.3, 0.1, 9)
        l.put(lp(wet(g * swell(3.0, 1.0, 1.6), "hall", 3.0, 0.9), 700), s, 0.060, p)
    for s in (14.6, 33.0):
        l.put(lp(wet(mix(lp(noise(2.5), 90) * env(2.5, 0.7, 0.2) * 3, modes(2.0, [71, 113, 187], 0.5)), "hall", 3.0, 0.8), 400), s, 0.050, R.uniform(-0.5, 0.5))
    for s in (1.2, 20.3, 20.9, 21.15):  # a tube that will not start
        l.put(bp(np.sign(np.sin(2 * np.pi * 120 * T(0.22))) * (R.random(int(0.22 * SR)) > 0.3), 900, 6000) * swell(0.22, 0.01, 0.1), s, 0.010, -0.8)
    return l.x


@sound(1, -9.0, 3)
def amb_arctic():
    l = Loop(36)
    l.colour(band(70, 500), 0.12, [(3, 0.45), (5, 0.3), (8, 0.15)])
    l.colour(band(500, 2400, 1.1), 0.035, [(4, 0.6), (7, 0.4)])
    for f, c in ((410, 4), (560, 5), (735, 3)):  # the wind finds its notes in the masts
        l.colour(lambda q, f=f: np.exp(-((q - f) / (f * 0.02)) ** 2), 0.016, [(c, 0.9), (c + 3, 0.5)])
    for s, p in ((5.5, 0.6), (6.1, 0.6), (16.0, -0.4), (24.8, 0.6), (25.3, 0.6), (31.7, -0.6)):
        l.put(lp(wet(modes(0.7, [890, 1310, 2070], 0.11), "valley", 1.4, 0.7), 3000), s, 0.014, p)
    return l.x


NOTE = lambda n: 440.0 * 2 ** ((n - 69) / 12)


def pad(f, d, bright=900, up=1.6, down=2.4):
    """Three detuned saws behind a soft filter."""
    t = T(d)
    x = sum(2 * ((f * (1 + c) * t + R.random()) % 1.0) - 1 for c in (-0.0035, 0.0006, 0.0041))
    return lp(lp(x, bright), bright * 1.6) * swell(d, up, down) * 0.3


def string(f, d, bright=1500):
    t = T(d)
    vib = 1 + 0.0035 * np.sin(2 * np.pi * 5.1 * t) * np.clip(t / 0.8, 0, 1)
    x = 2 * ((np.cumsum(f * vib) / SR) % 1.0) - 1
    return lp(x, bright) * swell(d, 0.5, 0.9) * 0.4


def drum(f=62, tau=0.28):
    return sat(mix(glide(f * 2.4, f, 1.2, 0.035) * env(1.2, tau, 0.002), lp(noise(1.2), 260) * env(1.2, 0.05) * 1.2, bp(noise(0.05), 800, 3000) * env(0.05, 0.006) * 0.3), 1.6)


@sound(1, -4.0, 4)
def mus_menu():
    """Evening over the harbour: eight slow bars in D minor with a four-note call."""
    bar = 6.0
    l = Loop(bar * 12)
    chords = [(38, 57, 62, 65, 64), (38, 57, 62, 65, 69), (34, 58, 62, 65, 69), (34, 53, 58, 62, 65), (31, 55, 58, 62, 69), (31, 55, 58, 62, 67), (33, 57, 62, 64, 69), (33, 57, 61, 64, 67),
              (38, 57, 62, 65, 64), (36, 55, 60, 64, 67), (34, 53, 58, 62, 69), (33, 52, 57, 61, 64)]
    for i, c in enumerate(chords):
        s = i * bar
        l.put(pad(NOTE(c[0]), bar + 2.5, 320, 1.0, 2.5), s, 0.75)
        l.put(np.sin(2 * np.pi * NOTE(c[0]) * T(bar + 1)) * swell(bar + 1, 0.8, 1.6), s, 0.20)
        for k, n in enumerate(c[1:]):
            l.put(pad(NOTE(n), bar + 3.0, 620 + 260 * np.sin(i / 12 * 2 * np.pi) + k * 60, 1.8, 3.0), s + k * 0.12, 0.17, (-0.7, 0.6, -0.3, 0.8)[k])
        l.put(drum(), s, 0.34)
        l.put(drum(74, 0.16), s + bar * 0.75, 0.13, 0.2)
        if i >= 4:
            for b in range(8):  # a clock somewhere
                l.put(clack(2600, 5, 0.008, 0.07, 0.4), s + b * bar / 8, 0.035 if b % 2 else 0.055, 0.4)
    call = [(74, 0.0), (69, 1.5), (77, 2.25), (76, 3.0)]
    for start, sh, g in ((1, 0, 0.11), (3, 0, 0.11), (6, 0, 0.13), (8, 0, 0.13), (10, -5, 0.11)):
        for n, o in call:
            l.put(bell(NOTE(n + sh), 3.2, 1.0, 0.6), start * bar + o, g, 0.25)
            l.put(bell(NOTE(n + sh - 12), 3.2, 1.2, 0.3), start * bar + o, g * 0.5, -0.25)
    for start, n, d in ((4, 62, 5.5), (5, 65, 5.5), (6, 64, 5.5), (7, 61, 5.0), (8, 69, 5.5), (9, 67, 5.5), (10, 65, 5.5), (11, 64, 5.0)):
        l.put(string(NOTE(n), d), start * bar + 0.2, 0.085, -0.5)
        l.put(string(NOTE(n - 12), d, 900), start * bar + 0.2, 0.09, 0.5)
    l.hall(4.2, 0.55)
    return l.x


def sting(chords, step, tail, mallet):
    """A short orchestral answer. Returns stereo, not looped."""
    l = Loop(step * len(chords) + tail)
    for i, c in enumerate(chords):
        last = i == len(chords) - 1
        d = tail - 0.6 if last else step * 1.15
        for k, n in enumerate(c):
            l.put(pad(NOTE(n), d, 1500 if last else 1100, 0.05 if last else 0.12, d * 0.6), i * step, 0.24, (k % 3 - 1) * 0.6)
        l.put(drum(58, 0.4 if last else 0.2), i * step, 0.6 if last else 0.4)
        l.put(bell(NOTE(mallet[i]), 2.6, 0.8), i * step + 0.02, 0.16, 0.2)
    w = np.stack([wet(l.x[:, c], "plate", 2.6, 0.45, 20 + c) for c in range(2)], 1)
    w[-int(0.8 * SR):] *= np.linspace(1, 0, int(0.8 * SR))[:, None]
    return w


@sound(1, -3.0, 4)
def mus_win():
    return sting([(38, 50, 57, 62, 65), (34, 50, 58, 62, 65), (36, 52, 60, 64, 67), (38, 50, 57, 62, 66, 69)], 0.62, 5.0, [74, 77, 79, 81])


@sound(1, -3.0, 4)
def mus_lose():
    return sting([(38, 50, 57, 62, 65), (36, 51, 58, 63), (34, 49, 58, 61), (26, 38, 45, 53, 56)], 0.85, 5.0, [77, 75, 73, 68])


@sound(1, -4.0, 4)
def mus_zombies():
    """Under the first rounds: a pulse, low strings that never settle, and something tapping."""
    bar = 4.0
    l = Loop(bar * 12)
    for i in range(12):
        s = i * bar
        root = (38, 38, 39, 38, 38, 38, 36, 37, 38, 41, 39, 37)[i]
        l.put(pad(NOTE(root), bar + 1.5, 260, 0.6, 1.5), s, 0.7)
        for b in range(8):
            l.put(drum(50, 0.12), s + b * 0.5, 0.20 if b in (0, 3, 6) else 0.07)
        l.put(string(NOTE(root + 24 + (0, 1, 0, 6)[i % 4]), bar + 0.8, 800), s, 0.09, -0.6)
        l.put(string(NOTE(root + 25 + (6, 0, 1, 0)[i % 4]), bar + 0.8, 700), s + 0.3, 0.07, 0.6)
        if i % 3 == 2:
            for k in range(5):
                l.put(clack(1900, 6, 0.014, 0.1), s + 2.0 + k * 0.16, 0.05 * (k + 1) / 5, 0.7)
        if i in (3, 7, 11):
            l.put(bell(NOTE(root + 48), 3.0, 1.1, 1.4), s + 1.0, 0.07, 0.4)
            l.put(bell(NOTE(root + 54), 3.0, 1.1, 1.4), s + 1.5, 0.06, 0.4)
    l.hall(3.6, 0.5)
    return l.x


# ---------------------------------------------------------------- the announcer

_tts = None


def line(key):
    global _tts
    if _tts is None:
        from kokoro_onnx import Kokoro
        _tts = Kokoro("/opt/kokoro/kokoro-v1.0.onnx", "/opt/kokoro/voices-v1.0.bin")
    text = json.load(open(os.path.join(HERE, "..", "game", "data", "lines.json")))[key]
    x, sr = _tts.create(text, voice="bf_emma", speed=1.08, lang="en-gb")
    x = ss.resample_poly(np.trim_zeros(np.asarray(x, float)), SR, sr)
    x = x / np.abs(x).max()
    # a field radio: narrow band, hard compression, a little dirt, and the key being pressed and let go
    x = bp(x, 340, 3300, 3)
    level = np.sqrt(lp(x ** 2, 18).clip(1e-7))
    x = sat(x / (level + 0.06) * 0.16, 1.7)
    hiss = bp(noise(len(x) / SR + 0.16), 500, 4200) * 0.016
    click = bp(noise(0.05), 800, 3800) * env(0.05, 0.007)
    return mix((hiss, 0, 1.0), (click, 0, 0.5), (x, 0.05, 1.0), (click[::-1] * 0.6 + bp(noise(0.05), 900, 3600) * 0.05, len(x) / SR + 0.07, 0.6))


for _k in json.load(open(os.path.join(HERE, "..", "game", "data", "lines.json"))):
    SOUNDS["vo_" + _k] = ((lambda k=_k: line(k)), 1, -3.0, 4)


# ---------------------------------------------------------------- output

def make(name):
    global R
    f, n, peak, q = SOUNDS[name]
    facts = []
    for i in range(n):
        R = np.random.default_rng(zlib.crc32(f"{name}{i}".encode()))
        x = np.asarray(f(), float)
        if x.ndim == 1:
            k = int(0.004 * SR)
            quiet = np.abs(x) > 10 ** (-62 / 20) * np.abs(x).max()
            x = x[:min(len(x), len(x) - np.argmax(quiet[::-1]) + k)]
            x[-k:] *= np.linspace(1, 0, k)
        x = x - x.mean(0)
        x *= 10 ** (peak / 20) / np.abs(x).max()
        out = f"{OUT}/{name}{'' if i == 0 else f'-{i + 1}'}"
        tmp = os.path.join(tempfile.gettempdir(), f"{name}{i}.{os.getpid()}.wav")  # not next to the result: the engine would import it
        with wave.open(tmp, "wb") as w:
            w.setnchannels(1 if x.ndim == 1 else 2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((x * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:a", "libvorbis", "-q:a", str(q), "-map_metadata", "-1", out + ".ogg"], check=True)
        os.remove(tmp)
        facts.append((name, i, len(x) / SR, float(np.sqrt((x ** 2).mean())), os.path.getsize(out + ".ogg")))
    return facts


def sheet(names, path):
    """Loudness over time and spectrum of each sound, to look at what nobody here can hear."""
    from PIL import Image, ImageDraw
    w, h, cols = 300, 190, 5
    im = Image.new("RGB", (w * cols, h * -(-len(names) // cols)), (14, 16, 18))
    dr = ImageDraw.Draw(im)
    for i, n in enumerate(names):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{OUT}/{n}.ogg", "-ac", "1", "-f", "s16le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, "<i2") / 32768
        ox, oy = (i % cols) * w, (i // cols) * h
        e = np.array([np.abs(c).max() if len(c) else 0 for c in np.array_split(x, w - 10)])
        for k, v in enumerate(e):
            dr.line([(ox + 5 + k, oy + 45 - v * 26), (ox + 5 + k, oy + 45 + v * 26)], fill=(224, 122, 63))
        _, _, s = ss.spectrogram(x, SR, nperseg=min(1024, max(64, len(x) // 8)), noverlap=None)
        fr = np.linspace(0, SR / 2, s.shape[0])
        rows = np.interp(np.geomspace(40, 16000, 110)[::-1], fr, np.arange(s.shape[0])).round().astype(int)
        db = np.clip((10 * np.log10(s[rows] + 1e-12) + 105) / 75, 0, 1)
        g = Image.fromarray((db * 255).astype(np.uint8)).resize((w - 10, 110))
        im.paste(Image.merge("RGB", (g.point(lambda v: int(v * 0.9)), g.point(lambda v: int(v * 0.75)), g.point(lambda v: min(255, int(v * 0.5 + 20))))), (ox + 5, oy + 76))
        dr.text((ox + 6, oy + 2), f"{n}  {len(x) / SR:.2f}s", fill=(230, 226, 214))
    im.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    args = sys.argv[1:]
    pic = args.pop(args.index("--sheet") + 1) if "--sheet" in args else None
    want = [a for a in args if a != "--sheet"]
    names = [n for n in SOUNDS if not want or any(n.startswith(w) for w in want)]
    with cf.ProcessPoolExecutor(4) as ex:
        facts = [f for r in ex.map(make, names) for f in r]
    print(f"{len(facts)} files, {sum(f[4] for f in facts) / 1e6:.2f} MB")
    for name, i, d, rms, size in facts:
        if i == 0:
            print(f"  {name:20s} {d:6.2f} s  rms {20 * np.log10(rms + 1e-9):6.1f} dB  {size / 1000:6.1f} KB")
    if pic:
        sheet(names, pic)

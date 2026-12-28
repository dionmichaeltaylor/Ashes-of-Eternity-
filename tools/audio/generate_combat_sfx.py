#!/usr/bin/env python3
"""Original, non-musical procedural SFX for Ashes of Eternity.

All samples are generated from seeded noise, damped inharmonic resonances,
envelopes, and synthesized transient layers. No recordings, commercial sample
packs, music, outside models, or copyrighted melodies. Run from repo root.
Requires Python, NumPy, SciPy and FFmpeg (only for the ambient Ogg encode).
The WAVs are the directly playable source assets; generator reproduces them.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import subprocess
import wave
from pathlib import Path
import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

SR = 32000
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "crypt" / "art" / "audio"
EPS = 1e-8
BANK: dict[str, np.ndarray] = {}
META: list[dict] = []

def time(d: float) -> np.ndarray:
    return np.arange(round(d * SR), dtype=np.float64) / SR

def env(t, attack=.004, fall=.09, hold=0., delay=0.):
    r = np.maximum(t-delay, 0.)
    rise = 1 - np.exp(-r/max(attack, 1/SR))
    down = np.exp(-np.maximum(r-hold, 0.) / max(fall, 1/SR))
    return np.where(t >= delay, rise * down, 0.)

def blend_envelope(t, pos=.42, gain=1.):
    x = t / max(t[-1], EPS)
    # Different anticipation and release slopes; reaches zero at both ends.
    return gain * np.where(x < pos, np.sin(np.clip(x/pos,0,1)*np.pi/2)**1.3,
                           np.cos(np.clip((x-pos)/(1-pos),0,1)*np.pi/2)**2.6)

def noise(t, rng, lo=80., hi=8000., order=3, *, circular=False):
    n = rng.normal(0, 1, len(t))
    if circular:
        # Periodic FFT filtering: exact wrap, no filter startup transient.
        f = np.fft.rfftfreq(len(n),1/SR)
        gate = (1/(1+(lo/np.maximum(f,1))**6)) * (1/(1+(f/max(hi,1))**8))
        n = np.fft.irfft(np.fft.rfft(n)*gate,n=len(n))
    else:
        sos=butter(order, [max(lo, 8), min(hi, SR*.48)], btype='bandpass', fs=SR,output='sos')
        n=sosfilt(sos,n)
    return n/(np.sqrt(np.mean(n*n))+EPS)

def chirp(t, start, end, decay=.1, phase=0.):
    f = end+(start-end)*np.exp(-t/max(decay,EPS))
    return np.sin(2*np.pi*np.cumsum(f)/SR+phase)

def modes(t, frequencies, decay, rng, jitter=.025):
    a=np.zeros(len(t))
    for i,f in enumerate(frequencies):
        f *= 1+rng.uniform(-jitter,jitter)
        a+=(1/(1+i*.5))*np.sin(2*np.pi*f*t+rng.uniform(-np.pi,np.pi))*env(t,.0008,decay/(1+i*.24))
    return a

def add_at(a, b, sample_index, scale=1.):
    at=max(0,int(sample_index)); n=min(len(b),len(a)-at)
    if n>0:a[at:at+n]+=b[:n]*scale

def grains(t,rng,count=9,first=.02,last=.28,weight=.15,low=1200,high=7500):
    a=np.zeros(len(t))
    for k in range(count):
        start=rng.uniform(first,min(last,t[-1]))
        q=time(rng.uniform(.012,.047))
        grain=noise(q,rng,low,high)*env(q,.0004,rng.uniform(.0025,.0115))
        add_at(a,grain,int(start*SR),weight*(1-.65*start/max(last,EPS))*rng.uniform(.5,1.4))
    return a

def finish(x, peak_db=-6., *, loop=False):
    x=np.asarray(x, dtype=np.float64)
    x-=np.mean(x)
    # gentle peak softening; keep attack and dynamic envelope rather than flat limiting
    scale=max(np.quantile(np.abs(x),.997),.2)
    x=np.tanh(x/scale*.75)
    if not loop:
        n=max(2,int(.002*SR)); x[:n]*=np.linspace(0,1,n)
        n=min(len(x)//3,int(.021*SR)); x[-n:]*=np.linspace(1,0,n)**2
    x=x/(np.max(np.abs(x))+EPS)*10**(peak_db/20)
    return x

def thump(t,rng,weight=1.):
    bass=chirp(t,135*weight,53*weight,.035)*env(t,.001,.076)
    chest=chirp(t,225*weight,109*weight,.018)*env(t,.0016,.035)
    hit=noise(t,rng,70,1050)*env(t,.001,.034)
    return .82*bass+.29*chest+.34*hit

def foot(rng,v=0,heavy=False):
    t=time(.24 if heavy else .20)
    # toe grit precedes heel-weight; less metal than an armoured strike.
    x=.47*thump(t,rng,.82 if heavy else 1.2)
    x+=.17*noise(t,rng,190,3100)*env(t,.001,.034)
    x+=.11*noise(t,rng,1450,7500)*env(t,.001,.022,delay=.025)
    if heavy:
        x+=.11*noise(t,rng,60,340)*env(t,.004,.09)
    return x

def dash(rng):
    t=time(.34)
    x=.43*noise(t,rng,120,460)*blend_envelope(t,.36)
    x+=.46*noise(t,rng,500,2100)*blend_envelope(t,.28)
    x+=.21*noise(t,rng,2200,7600)*blend_envelope(t,.43)
    x+=.12*noise(t,rng,260,2600)*env(t,.002,.06,delay=.14)
    return x

def brief_wind(rng):
    t=time(.27)
    x=.44*noise(t,rng,160,750)*blend_envelope(t,.65)
    x+=.28*noise(t,rng,1100,4800)*blend_envelope(t,.78)
    x+=.13*grains(t,rng,6,.08,.23,.5,700,3600)
    return x

def heavy_wind(rng):
    t=time(.55)
    # two different organic bracing pulses, stronger near the attack lock.
    pulse=lambda center,width:np.exp(-.5*((t-center)/width)**2)
    x=.32*noise(t,rng,55,310)*(pulse(.16,.075)+1.1*pulse(.39,.073))
    x+=.27*noise(t,rng,350,1100)*(pulse(.16,.045)+pulse(.37,.068))
    x+=.28*modes(t,[118,179,302],.12,rng)*blend_envelope(t,.56)
    x+=.11*grains(t,rng,6,.30,.49,.6,450,2200)
    return x

def swing(rng):
    t=time(.20)
    x=.46*noise(t,rng,700,2600)*blend_envelope(t,.30)
    x+=.30*noise(t,rng,2300,8400)*blend_envelope(t,.46)
    return x

def flesh(rng,soft=False):
    t=time(.31)
    x=.66*thump(t,rng,rng.uniform(.85,1.12))
    x+=.24*noise(t,rng,190,1500)*env(t,.0018,.053)
    if not soft:
        x+=.22*noise(t,rng,450,3800)*env(t,.002,.041,delay=.012)
        x+=.10*grains(t,rng,6,.012,.14,.65,850,3600)
    else:
        x+=.105*noise(t,rng,1050,3600)*env(t,.001,.024)
    return x

def armor(rng):
    t=time(.39)
    x=.45*thump(t,rng,1.05)
    x+=.22*noise(t,rng,650,7100)*env(t,.0007,.021)
    x+=.30*modes(t,[723,1244,1819,2691,3977],.072,rng)
    x+=.11*grains(t,rng,4,0.02,.17,.5,1200,6400)
    return x

def slam(rng):
    t=time(.70)
    x=.69*chirp(t,102,38,.10)*env(t,.001,.16)
    x+=.31*thump(t,rng,.7)
    x+=.36*noise(t,rng,75,750)*env(t,.0015,.12)
    x+=.21*noise(t,rng,700,3900)*env(t,.001,.045)
    x+=.24*grains(t,rng,18,.035,.48,.85,800,7300)
    x+=.14*noise(t,rng,160,660)*env(t,.025,.21,delay=.11)
    return x

def collapse(rng):
    t=time(.48)
    x=.39*thump(t,rng,.8)*0.9
    x+=.16*noise(t,rng,140,1200)*env(t,.008,.14)
    x+=.16*noise(t,rng,600,3800)*env(t,.008,.07,delay=.12)
    x+=.12*grains(t,rng,8,.05,.36,.55,450,4000)
    return x

def staff_wind(rng):
    t=time(.19)
    x=.37*noise(t,rng,150,920)*blend_envelope(t,.50)
    x+=.20*noise(t,rng,1400,4500)*blend_envelope(t,.65)
    x+=.10*modes(t,[315,763,1409],.037,rng)
    return x

def charge(rng):
    t=time(.44)
    x=.35*noise(t,rng,160,610)*blend_envelope(t,.70)
    x+=.20*noise(t,rng,700,2700)*blend_envelope(t,.76)
    x+=.13*chirp(t,86,129,.13)*blend_envelope(t,.60)
    x+=.07*grains(t,rng,5,.04,.35,.35,950,3800)
    return x

def fire(rng):
    t=time(.42)
    x=.69*chirp(t,155,63,.045)*env(t,.0015,.085)
    x+=.31*noise(t,rng,330,2900)*env(t,.001,.064)
    x+=.22*noise(t,rng,1900,9500)*env(t,.003,.10)
    x+=.25*grains(t,rng,14,.015,.24,.75,1000,9800)
    return x

def blood(rng):
    t=time(.39)
    x=.57*chirp(t,135,60,.048)*env(t,.001,.10)
    x+=.37*noise(t,rng,170,1450)*env(t,.006,.092)
    x+=.20*noise(t,rng,800,3300)*blend_envelope(t,.26)
    # bodily pressure, not water splash or ice. The spell core is unchanged by gore.
    x+=.07*grains(t,rng,4,.025,.15,.5,550,2600)
    return x

def earth(rng):
    t=time(.45)
    x=.62*chirp(t,110,42,.060)*env(t,.001,.115)
    x+=.35*noise(t,rng,80,1100)*env(t,.001,.082)
    x+=.20*noise(t,rng,1300,6200)*env(t,.001,.035)
    x+=.26*grains(t,rng,14,.018,.30,.65,700,6200)
    return x

def lightning(rng):
    t=time(.38)
    x=.35*chirp(t,210,55,.014)*env(t,.0008,.060)
    x+=.42*noise(t,rng,420,7000)*env(t,.0005,.016)
    x+=.23*noise(t,rng,2500,11700)*env(t,.0005,.037)
    for at in [.018,.045,.074,.122]:
        q=time(.065);b=noise(q,rng,1600,11500)*env(q,.0004,.014)
        add_at(x,b,int(at*SR),.36*(1-at/.17))
    return x

def celestial(rng):
    t=time(.51)
    # One single non-melodic airy impact; intentionally inharmonic frequency ratios.
    x=.18*noise(t,rng,300,1400)*env(t,.002,.11)
    x+=.13*noise(t,rng,2400,9200)*env(t,.003,.18)
    x+=.28*modes(t,[582,947,1573,2231,3619],.14,rng,.018)
    x+=.2*chirp(t,151,92,.045)*env(t,.004,.07)
    return x

def ambient_loop(rng):
    t=time(6.0)
    # All modulation frequencies are integer cycle counts per loop, avoiding a seam.
    n1=noise(t,rng,65,390,circular=True)
    n2=noise(t,rng,330,1650,circular=True)
    n3=noise(t,rng,1250,4500,circular=True)
    m=.70+.16*np.sin(2*np.pi*t/6+.7)+.09*np.sin(2*np.pi*t*2/6+1.9)
    x=.38*n1*m+.17*n2*(.6+.3*np.sin(2*np.pi*t/6+2.4))+.06*n3
    # Very soft ash/fire rustle, unique loop no tune/pulse.
    ring=noise(t,rng,480,1200,circular=True)
    x+=.065*ring*(.6+.18*np.sin(2*np.pi*t*3/6+.36))
    return x

def to_pcm(a):
    return np.round(np.clip(a,-.999,.999)*32767).astype("<i2").tobytes()

def write_wav(path,x,rate=SR):
    with wave.open(str(path),"wb") as f:
        f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes(to_pcm(x))

def save(name, x, peak_db, rate=24000):
    x=finish(x,peak_db)
    if rate != SR:
        d=math.gcd(rate,SR);x=resample_poly(x,rate//d,SR//d)
        x*=10**(peak_db/20)/(np.max(np.abs(x))+EPS)
    path=OUT/(name+".wav")
    write_wav(path,x,rate)
    BANK[name]=resample_poly(x,SR//math.gcd(SR,rate),rate//math.gcd(SR,rate)) if rate!=SR else x
    META.append({"file":path.name,"samples":len(x),"sample_rate_hz":rate,"channels":1,
                 "peak_dbfs":round(20*math.log10(np.max(np.abs(x))+EPS),2),
                 "rms_dbfs":round(20*math.log10(np.sqrt(np.mean(x*x))+EPS),2),
                 "duration_s":round(len(x)/rate,5),"sha256":hashlib.sha256(path.read_bytes()).hexdigest()})

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--preview-dir",type=Path)
    args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    base=20261228
    def render(name,func,peak,rate=24000):
        seed=base+sum((i+1)*ord(c) for i,c in enumerate(name))*31
        save(name,func(np.random.default_rng(seed)),peak,rate)
    for i in range(3):
        render(f"player_step_{i+1}",lambda r:foot(r),-10.)
    for i in range(2):
        render(f"enemy_step_{i+1}",lambda r:foot(r,heavy=True),-9.)
        render(f"flesh_hit_{i+1}",lambda r:flesh(r),-6.)
        render(f"flesh_soft_{i+1}",lambda r:flesh(r,soft=True),-7.)
        render(f"armour_hit_{i+1}",armor,-5.5,32000)
        render(f"heavy_impact_{i+1}",slam,-4.5,32000)
        render(f"collapse_{i+1}",collapse,-8.)
    for name,fn,peak,rate in [
        ("dash",dash,-8.,24000),("staff_windup",staff_wind,-11.,24000),("charge_start",charge,-9.,24000),
        ("enemy_light_tell",brief_wind,-9.,24000),("enemy_heavy_tell",heavy_wind,-6.5,24000),
        ("enemy_swing",swing,-9.,24000),("cast_fire",fire,-6.,32000),
        ("cast_blood",blood,-6.5,24000),("cast_earth",earth,-5.5,32000),
        ("cast_lightning",lightning,-6.,32000),("cast_celestial",celestial,-8.,32000)]:
        render(name,fn,peak,rate)
    ambient=finish(ambient_loop(np.random.default_rng(base+177)), -17.,loop=True)
    # Keep ambient memory small; FFT periodic resample prevents edge transient.
    from scipy.signal import resample
    am=resample(ambient,6*22050)
    am=am/(np.max(np.abs(am))+EPS)*10**(-17/20)
    tmp=OUT/"greyhaven_wind_tmp.wav"
    write_wav(tmp,am,22050)
    ambpath=OUT/"greyhaven_wind.ogg"
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(tmp),"-ac","1","-c:a","libvorbis","-q:a","4",str(ambpath)],check=True)
    tmp.unlink()
    META.append({"file":ambpath.name,"sample_rate_hz":22050,"channels":1,"duration_s":6.,
                 "source_peak_dbfs":-17.,"loop":"periodic filtered noise; no music",
                 "sha256":hashlib.sha256(ambpath.read_bytes()).hexdigest()})
    (OUT/"SFX_MANIFEST.json").write_text(json.dumps({"status":"ORIGINAL NON-MUSICAL SYNTHESIZED SFX", "seed":base,
       "generator":"tools/audio/generate_combat_sfx.py", "assets":META},indent=2)+"\n")
    if args.preview_dir:
        make_preview(args.preview_dir,ambient)
    print(f"{len(META)} assets, {sum(p.stat().st_size for p in OUT.iterdir() if p.is_file()):,} bytes incl manifest")

def make_preview(out,ambient):
    out.mkdir(parents=True,exist_ok=True)
    cues=[]
    names=["player_step_1","player_step_2","enemy_step_1","dash","staff_windup","charge_start",
           "cast_fire","cast_blood","cast_earth","cast_lightning","cast_celestial","enemy_light_tell",
           "enemy_heavy_tell","enemy_swing","flesh_hit_1","flesh_soft_1","armour_hit_1",
           "heavy_impact_1","collapse_1"]
    starts=[.7,1.2,1.8,2.45,3.25,3.9,5.0,6.0,7.0,8.0,9.0,10.15,10.9,11.7,12.35,13.15,14.0,14.9,16.0]
    d=20.8;t=time(d);mix=np.zeros(len(t))
    # Audible audition ambience ends naturally; do not use this reel as game soundtrack.
    am=np.resize(ambient,len(t));am*=.80*env(t,.3,200.0)*np.minimum(1,(d-t)/.6)
    mix+=am
    for i,(n,at) in enumerate(zip(names,starts)):
        add_at(mix,BANK[n],round(at*SR),.76)
        cues.append({"seconds":at,"sample":n})
    # Brief representative overlapping sequence in the final seconds, not music.
    for n,at,gain in [("enemy_heavy_tell",17.25,.55),("charge_start",17.37,.45),("player_step_3",17.75,.36),
                      ("cast_earth",17.95,.64),("heavy_impact_2",18.22,.71),("flesh_hit_2",18.27,.45),("collapse_2",19.0,.55)]:
        add_at(mix,BANK[n],round(at*SR),gain);cues.append({"seconds":at,"sample":n})
    peak=max(np.max(np.abs(mix)),EPS)
    if peak>.83:mix*=.83/peak
    wav=out/"Ashes_Greyhaven_Original_Combat_SFX_Audition.wav"
    mp3=out/"Ashes_Greyhaven_Original_Combat_SFX_Audition.mp3"
    write_wav(wav,mix)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(wav),"-c:a","libmp3lame","-b:a","128k",str(mp3)],check=True)
    (out/"Ashes_Greyhaven_SFX_Audition_Cues.json").write_text(json.dumps({"description":"Original non-musical SFX audition; hand-arranged level, not measured in-game mix","duration_s":d,"peak_dbfs":round(20*math.log10(np.max(np.abs(mix))+EPS),2),"cues":cues},indent=2)+"\n")
    print("Audition",mp3,round(20*math.log10(np.max(np.abs(mix))+EPS),2),"dBFS")

if __name__=="__main__":main()

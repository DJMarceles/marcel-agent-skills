"""Bereken op een vast schaalmodel een Energy-schatting voor een 4/4-playlist."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

import numpy as np
from scipy.fft import rfft
from scipy.signal import find_peaks
from rekordbox_xml import audio_path, playlist

SR, FFT, HOP = 22050, 1024, 256
EDGES = [32, 65, 105, 165, 270, 430, 700, 1150, 1850, 3000, 4800, 7500, 10000]
FREQ = np.fft.rfftfreq(FFT, 1/SR)
HANN = np.hanning(FFT).astype("f")
WEIGHTS = 2 * HANN.dot(HANN) * FFT
BANDS = [(FREQ >= left) & (FREQ < right) for left, right in zip(EDGES, EDGES[1:])]


def quant(values, pct):
    return float(np.percentile(values, pct))


def db(v):
    return 10*np.log10(np.maximum(1e-14,v))


def clip(v, lo, hi):
    return np.clip((v-lo)/(hi-lo),0,1)


def features(track, structural_cues):
    nodes = track.findall("TEMPO")
    if not nodes or any(n.get("Metro") != "4/4" for n in nodes):
        raise ValueError("De analyse vereist een geëxporteerd 4/4-beatgrid.")
    timing = sorted((float(n.attrib["Inizio"]),float(n.attrib["Bpm"]),int(n.attrib["Battito"])) for n in nodes)
    for start,bpm,count in timing:
        if not math.isfinite(start) or not math.isfinite(bpm) or bpm<=0 or count not in (1,2,3,4):
            raise ValueError("Ongeldige TEMPOnode.")
    bpms = [n[1] for n in timing]
    if max(bpms) / min(bpms) > 1.005:
        raise ValueError("Tempovariatie boven 0,5%. Controleer de energie muzikaal per segment.")
    for previous,current in zip(timing,timing[1:]):
        pstart,pbpm,_ = previous
        delta_beats=(current[0]-pstart)*pbpm/60
        if abs(delta_beats-round(delta_beats)) > 0.18:
            raise ValueError("TEMPOnodes verschillen meer dan 0,18 beat in fase. Controleer het beatgrid.")
    start,bpm,count = timing[-1]
    beat = 60/bpm
    origin = start - (count-1)*beat
    raw = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-threads","1","-i",str(audio_path(track)),
                                   "-map","0:a:0","-vn","-ac","1","-ar",str(SR),"-f","f32le","-"])
    audio = np.frombuffer(raw, dtype="<f4")
    duration = len(audio)/SR
    # Slot numbers in collection XML are zero-based. Loops are not structural drop cues.
    cues = {c.get("Num"):float(c.attrib["Start"]) for c in track.findall("POSITION_MARK")
            if c.get("Type") == "0" and c.get("Num") in ("0","2")}
    use_cues = bool(structural_cues and "0" in cues and "2" in cues and 0 <= cues["0"] < cues["2"] < duration)
    core_start = max(start, min(cues["0"], duration*.14) if use_cues else duration*.14)
    core_end = min(max(cues["2"]+16*beat, duration*.86) if use_cues else duration*.86, duration-2*beat)
    if core_end-core_start < 24*beat:
        raise ValueError("Minder dan 24 beats in het meetvenster. Controleer lengte en laatste tempowissel.")
    frame = np.lib.stride_tricks.sliding_window_view(np.pad(audio,(FFT//2,FFT//2)),FFT)[::HOP]
    P = np.empty((len(frame),len(BANDS)),dtype="f")
    for start_frame in range(0,len(frame),512):
        chunk=frame[start_frame:start_frame+512]
        spec=np.abs(rfft(chunk*HANN,axis=1))**2
        for k,mask in enumerate(BANDS):
            P[start_frame:start_frame+len(chunk),k] = 4*spec[:,mask].sum(axis=1)/WEIGHTS
    t = np.arange(len(P))*HOP/SR
    inside = (t>=core_start) & (t<core_end)
    ref = np.percentile(P[inside].sum(axis=1),85)
    if not np.isfinite(ref) or ref <= 1e-14:
        raise ValueError("Geen meetbaar audiosignaal in het meetvenster.")
    P=P/ref
    level=db(P.sum(axis=1))
    # Positive spectral changes per 23 ms, restricted to audible log bands.
    level_band=db(P+10**(-44/10))
    rise=np.maximum(0,level_band-np.roll(level_band,2,axis=0));rise[:2]=0
    def attacks(lo,hi):
        v=np.sort(rise[:,lo:hi],axis=1)
        novelty=.55*v[:,-1]+.45*v[:,-2]
        peaks,_=find_peaks(novelty,height=2.7,prominence=1.9,distance=round(.070*SR/HOP))
        audible=np.max(level_band[peaks,lo:hi],axis=1)>-33
        return t[peaks[audible]]
    upper=attacks(8,12)
    mid=attacks(4,9)
    low=db(P[:,:2].sum(axis=1))
    punch=db(P[:,1:3].sum(axis=1))
    highs=db(P[:,9:].sum(axis=1))
    body=db(P[:,:4].sum(axis=1))
    centres=origin+np.arange(0,int((duration-origin)/beat))*beat
    centres=centres[(centres>=core_start)&((centres+beat)<=core_end)]
    def levels(vec,offsets,func):
        idx=np.rint((centres[:,None]+np.asarray(offsets)[None,:]*beat)*SR/HOP).astype(int)
        return func(vec[np.clip(idx,0,len(vec)-1)],axis=1)
    # Fractions of a beat. Pre-onset windows tolerate minor grid placement variation.
    on=np.linspace(-.035,.24,11)
    off=np.linspace(.37,.88,16)
    l_on=levels(low,on,np.max); p_on=levels(punch,on,np.max)
    contrast_l=l_on-levels(low,off,np.median);contrast_p=p_on-levels(punch,off,np.median)
    # A continuously audible bass line by itself is insufficient to qualify a kick.
    beatstrength=.48*clip(l_on,-10,1)+.22*clip(p_on,-11,-1)+.3*clip(.55*contrast_l+.45*contrast_p,2,15)
    active=(beatstrength>.53)&((contrast_l>2.5)|(contrast_p>3.5))
    def count_onsets(times,off_only=False):
        if off_only:
            phase=np.mod((times-origin)/beat+.5,1)-.5
            times=times[np.abs(phase)>.16]
        left=centres-.08*beat
        return np.searchsorted(times,left+beat)-np.searchsorted(times,left)
    hats=count_onsets(upper);offhats=count_onsets(upper,True)
    mids=count_onsets(mid);offmids=count_onsets(mid,True)
    # Aggregate in eight-beat windows for stable measurements within musical parts.
    groups=len(centres)//8
    if groups < 3:
        raise ValueError("Minder dan drie volledige acht-beatvensters. Beoordeel dit nummer muzikaal.")
    def group(v):return np.asarray(v[:groups*8]).reshape(groups,8).mean(axis=1)
    active_rate=group(active)
    loud=group(levels(level,np.linspace(0,.99,20),np.mean))
    main=(active_rate>=.625)&(loud>=max(-12,quant(loud,85)-7))
    if main.sum()<3:main=loud>=quant(loud,65)
    def main_measure(v):return quant(group(v)[main],60)
    return {
        'bpm':60/beat,'duration_s':round(duration,2),
        'kick_db':main_measure(l_on),'punch_db':main_measure(p_on),
        'kick_contrast_db':main_measure(np.maximum(contrast_l,0)),
        'punch_contrast_db':main_measure(np.maximum(contrast_p,0)),
        'upper_attacks_per_beat':main_measure(hats),'off_upper_per_beat':main_measure(offhats),
        'mid_attacks_per_beat':main_measure(mids),'off_mid_per_beat':main_measure(offmids),
        'bright_db':main_measure(levels(highs,np.linspace(0,.99,20),np.mean)),
        'bassbed_db':main_measure(levels(body,np.linspace(0,.99,20),np.mean)),
        'active_beats_ratio':float(active.mean()),'driving_sections_ratio':float(main.mean()),
        'core_start_s':round(centres[0],2),'core_end_s':round(centres[-1]+beat,2),
        'main_windows':int(main.sum()),
        'sections':int(groups),
        'tempo_nodes':len(nodes), 'structural_cues_used':use_cues
    }


def unit(x,low,high):
    return min(1.,max(0.,(x-low)/(high-low)))
def score(m):
    def scale(k,a,b):return unit(m[k],a,b)
    kick=(.36*scale('kick_db',-3,4)+.22*scale('punch_db',-5,3)
          +.28*scale('kick_contrast_db',2,18)+.14*scale('punch_contrast_db',3,22))
    rhythm=(.5*scale('off_upper_per_beat',0,3)+.24*scale('upper_attacks_per_beat',.8,4)
            +.26*scale('off_mid_per_beat',.15,3))
    bass=scale('bassbed_db',-15,-3)
    bright=scale('bright_db',-35,-16)
    sustained=(.62*scale('driving_sections_ratio',.12,.86)+.38*scale('active_beats_ratio',.12,.87))
    tempo=scale('bpm',90,145)
    components={'kick':kick,'rhythm':rhythm,'sustained':sustained,'upper_band':bright,'bass_weight':bass,'tempo':tempo}
    weights={'kick':.26,'rhythm':.27,'sustained':.17,'upper_band':.14,'bass_weight':.10,'tempo':.06}
    x=1+9*sum(components[k]*w for k,w in weights.items())
    # Round halves upward; keep unrounded for audit, never rank-assign scores.
    return {'score':math.floor(x+.5),'score_continuous':round(x,3),
            'components_0_1':{k:round(v,3) for k,v in components.items()},
            'measurements':{k:(round(v,3) if isinstance(v,float) else v) for k,v in m.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xml",type=Path)
    parser.add_argument("playlist")
    parser.add_argument("output",type=Path)
    parser.add_argument("--structural-cues",action="store_true",help="Gebruik A als eerste break en C als laatste drop wanneer die rollen bevestigd zijn.")
    args=parser.parse_args()
    names, tracks = playlist(args.xml,args.playlist)
    rows=[]
    for index, track in enumerate(tracks, 1):
        try:
            row=score(features(track,args.structural_cues))
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as err:
            raise ValueError(f"#{index} {track.get('Name')!r}: {err}") from err
        rows.append({"index":index,"track_id":track.attrib["TrackID"],"title":track.attrib["Name"],
                     "artist":track.get("Artist",""),**row})
    with args.output.open("x", encoding="utf-8") as file:
        json.dump({"model":"dj-drive-v1","playlist_path":names,"tracks":rows},file,indent=2,ensure_ascii=False,allow_nan=False)
        file.write("\n")


if __name__=="__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, ET.ParseError, ArithmeticError) as err:
        sys.exit(str(err))

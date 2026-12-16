"""Gesture Studio. Start in DRAW; Mac actions are opt-in per mode."""
import json
import logging
import math
from pathlib import Path
import time
import cv2
import numpy as np
from hand_tracking import Tracker, finger_pose, pinch_ratio, matches, skeleton, clamp
from mac_actions import Mac
from drawing import Drawing, cube

ROOT=Path(__file__).resolve().parent
MODES={'1':'VOLUME','2':'MOUSE','3':'DESKTOP / SHAZAM','4':'3D CUBE','5':'AIR DRAW'}
SYSTEM={'1','2','3'}
LOG=ROOT/'gesture_feedback.log'
logging.basicConfig(filename=LOG,level=logging.INFO,format='%(asctime)s %(message)s')

def load():
    cfg=json.loads((ROOT/'gestures.json').read_text())
    t=cfg['tracking']
    if not 0<t['pinch_on']<t['pinch_off']: raise ValueError('pinch_on must be below pinch_off')
    if not 0<t['smoothing']<=1: raise ValueError('smoothing must be in (0,1]')
    if cfg['volume']['min_ratio']>=cfg['volume']['max_ratio']: raise ValueError('volume ratio limits invalid')
    if not cfg['drawing']['colors_bgr']: raise ValueError('At least one color required')
    for name,r in cfg['bindings'].items():
        p=r.get('pose','****')
        if len(p)!=4 or any(c not in '01*' for c in p) or r['mode'] not in MODES: raise ValueError(f'Invalid binding: {name}')
    return cfg

def text(img,s,x,y,scale=.5,color=(230,235,240),thick=1):
    cv2.putText(img,str(s),(x,y),cv2.FONT_HERSHEY_SIMPLEX,scale,color,thick,cv2.LINE_AA)

def wrap(s,n=40):
    out=[]; line=''
    for word in s.split():
        if line and len(line)+len(word)+1>n: out.append(line); line=''
        while len(word)>n:
            if line: out.append(line); line=''
            out.append(word[:n]); word=word[n:]
        line=(line+' '+word).strip()
    if line: out.append(line)
    return out

def panel(frame,mode,armed,pose,ratio,pinch,active,cfg,feedback,draw,volume,fps,hold):
    h,w=frame.shape[:2]; panelw=395; ph=max(h,720)
    img=np.full((ph,w+panelw,3),(25,27,33),np.uint8); img[:h,:w]=frame
    x=w+16; y=28
    text(img,'GESTURE STUDIO',x,y,.68,(100,240,195),2); y+=30
    text(img,MODES[mode],x,y,.7,(255,255,255),2); y+=25
    text(img,'MAC ENABLED' if armed else ('LOCAL MODE' if mode not in SYSTEM else 'PREVIEW - press A'),x,y,.53,(100,240,195) if armed or mode not in SYSTEM else (80,185,255)); y+=28
    text(img,f'LIVE   {fps:.0f} FPS',x,y,.45,(160,165,180)); y+=24
    text(img,'Index  Middle  Ring  Pinky',x,y,.43); y+=20
    for i,c in enumerate(pose):
        xx=x+15+i*76; cv2.circle(img,(xx,y),8,(100,230,160) if c=='1' else (80,85,100),-1); text(img,c,xx+13,y+5,.45)
    y+=28; text(img,f'Pinch {ratio:.2f}   '+('CLOSED' if pinch else 'OPEN'),x,y,.49); y+=20
    cv2.rectangle(img,(x,y),(x+345,y+9),(65,70,80),-1)
    cv2.rectangle(img,(x,y),(x+int(clamp(ratio/1.5)*345),y+9),(100,230,160),-1); y+=30
    text(img,'RECOGNIZED: '+(', '.join(active) if active else 'none'),x,y,.49,(100,240,195),1); y+=23
    if mode=='1':
        text(img,f'Target volume: {volume:.0f}%',x,y,.58); y+=24
    elif mode=='3' and 'shazam' in active:
        text(img,f'Hold rock: {hold:.1f}s',x,y,.48); y+=24
    elif mode=='5':
        text(img,f'Strokes: {len(draw.strokes)}   Width: {cfg["drawing"]["width"]}',x,y,.48); y+=22
        for i,c in enumerate(cfg['drawing']['colors_bgr'][:4]):
            xx=x+i*42; cv2.rectangle(img,(xx,y),(xx+32,y+23),tuple(c),-1)
            if i==draw.color: cv2.rectangle(img,(xx-2,y-2),(xx+34,y+25),(255,255,255),2)
        y+=40
    text(img,'GESTURE GUIDE',x,y,.48,(160,165,180)); y+=22
    for name,r in cfg['bindings'].items():
        if r['mode']!=mode: continue
        color=(100,240,195) if name in active else (210,215,225)
        text(img,name.upper()+'  '+r.get('pose','2 hands'),x,y,.48,color); y+=18
        for line in wrap(r.get('description',''))[:2]: text(img,line,x+8,y,.42); y+=17
        y+=4
    y+=4; text(img,'SYSTEM FEEDBACK',x,y,.48,(160,165,180)); y+=22
    color=(90,110,255) if feedback.startswith('ERROR') else (100,240,195) if feedback.startswith('VERIFIED') else (220,220,225)
    for line in wrap(feedback,43)[:4]: text(img,line,x,y,.45,color); y+=19
    y=max(y+8,ph-85); y=min(y,ph-65)
    text(img,'1 Volume  2 Mouse  3 Mac  4 Cube  5 Draw',x,y,.39); y+=18
    text(img,'A arm  T test  R reload  Q quit  K Shazam',x,y,.39); y+=18
    text(img,'6-9 color  +/- width  U undo  C clear',x,y,.39); y+=18
    text(img,'B canvas  S save PNG',x,y,.39)
    return img

def main():
    cfg=load(); tracker=None; cap=None; mac=Mac(); draw=Drawing(); draw.white=cfg['drawing']['background']=='white'
    mode='5'; armed=False; pinched=False; cursor=None; drawpoint=None; last_hand=None; vol=50.; lastvol=None; timers={}; swipe=None; rock_start=None; fired=False; cube_state=None; feedback='Ready - drawing works without Accessibility'; fps=0.; prev_time=time.monotonic(); window='Gesture Studio'
    def report(message,log=True):
        nonlocal feedback
        feedback=message
        if log: logging.info(message); print(message,flush=True)
    def allowed(name,now,interval):
        if now-timers.get(name,-1000)<interval: return False
        timers[name]=now; return True
    def reset():
        nonlocal pinched,cursor,drawpoint,last_hand,swipe,rock_start,fired,lastvol
        pinched=False; cursor=None; drawpoint=None; last_hand=None; swipe=None; rock_start=None; fired=False; lastvol=None; draw.lift()
    try:
        cap=cv2.VideoCapture(cfg['camera']['index'])
        if not cap.isOpened(): raise RuntimeError('Camera unavailable: check macOS Camera permission')
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,cfg['camera']['width']); cap.set(cv2.CAP_PROP_FRAME_HEIGHT,cfg['camera']['height'])
        tracker=Tracker(ROOT,cfg['camera']['confidence']); cv2.namedWindow(window,cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window,1200,680)
        while True:
            ok,frame=cap.read()
            if not ok: raise RuntimeError('Camera frame unavailable')
            frame=cv2.flip(frame,1); h,w=frame.shape[:2]; now=time.monotonic(); fps=.9*fps+.1/max(now-prev_time,.001); prev_time=now
            hands=tracker.detect(frame); t=cfg['tracking']; pose='----'; r=0.; active=[]; hold=0.; p=None; old=pinched
            if hands:
                p=max(hands,key=lambda q:np.linalg.norm(q[0]-q[9])) if last_hand is None else min(hands,key=lambda q:np.linalg.norm(q[0,:2]-last_hand))
                last_hand=p[0,:2].copy(); pose=finger_pose(p,t['finger_cosine']); r=pinch_ratio(p); pinched=r<(t['pinch_off'] if pinched else t['pinch_on'])
                active=[name for name,rule in cfg['bindings'].items() if rule['mode']==mode and matches(rule,pose,pinched,len(hands))]
                x,y=p[8,:2]; point=np.array([x,y]); smooth=t['smoothing']
                try:
                    if 'volume' in active:
                        vcfg=cfg['volume']; target=clamp((r-vcfg['min_ratio'])/(vcfg['max_ratio']-vcfg['min_ratio']))*100; vol=(1-smooth)*vol+smooth*target
                        if armed and (lastvol is None or abs(vol-lastvol)>=vcfg['deadband']) and allowed('volume',now,vcfg['interval']):
                            report(mac.volume(round(vol))); lastvol=vol
                    if mode=='2':
                        if 'pointer' in active or 'click' in active:
                            if armed:
                                sw,sh=mac.ready().size(); m=cfg['mouse']['margin']; target=np.array([clamp((x/w-m)/(1-2*m),.01,.99)*sw,clamp((y/h-m)/(1-2*m),.01,.99)*sh]); cursor=target if cursor is None else (1-smooth)*cursor+smooth*target
                                if allowed('move',now,.05): report(mac.move(tuple(cursor.astype(int))),False)
                                if 'click' in active and not old: report(mac.click())
                        elif 'scroll' in active:
                            cursor=None; off=.5-y/h
                            if armed and abs(off)>cfg['mouse']['scroll_deadzone'] and allowed('scroll',now,cfg['mouse']['scroll_interval']): report(mac.scroll(1 if off>0 else -1))
                        else: cursor=None
                    if mode=='3':
                        if 'shazam' in active:
                            if rock_start is None: rock_start=now
                            hold=now-rock_start
                            if armed and not fired and hold>=cfg['bindings']['shazam'].get('hold',.8): report(mac.shazam(cfg['shazam'])); fired=True
                        else: rock_start=None; fired=False
                        if 'desktop' in active:
                            wx=p[0,0]/w
                            if swipe is None or now-swipe[1]>t['swipe_seconds']: swipe=(wx,now)
                            dx=wx-swipe[0]
                            if abs(dx)>t['swipe_distance'] and allowed('swipe',now,1.3):
                                if armed: report(mac.desktop(dx))
                                else: report('PREVIEW swipe '+('right' if dx>0 else 'left'),False)
                                swipe=(wx,now)
                        else: swipe=None
                    if mode=='4' and 'cube' in active:
                        a,b=sorted(hands,key=lambda q:q[0,0]); pa,pb=a[8,:2],b[8,:2]; center=(pa+pb)/2; d=pb-pa
                        cube_state=(center,clamp(np.linalg.norm(d)*1.5,65,600),(center[0]/w-.5)*5,(center[1]/h-.5)*4,math.atan2(d[1],d[0]))
                    if mode=='5':
                        if 'erase' in active or 'draw' in active:
                            drawpoint=point if drawpoint is None else (1-smooth)*drawpoint+smooth*point
                            draw.add(drawpoint,'erase' in active,cfg)
                        else: draw.lift(); drawpoint=None
                except Exception as e:
                    armed=False; report('ERROR '+str(e)); reset()
            else: reset()
            if mode=='5':
                frame=draw.render(frame,cfg)
                if p is not None: cv2.circle(frame,tuple(p[8,:2].astype(int)),9,(90,100,255) if 'erase' in active else tuple(cfg['drawing']['colors_bgr'][draw.color%len(cfg['drawing']['colors_bgr'])]),2,cv2.LINE_AA)
            for hand in hands: skeleton(frame,hand)
            if mode=='4':
                if cube_state is None: cube_state=(np.array([w/2,h/2]),200.,.5,.4,0.)
                cube(frame,*cube_state)
            msg=mac.poll()
            if msg: report(msg)
            cv2.imshow(window,panel(frame,mode,armed,pose,r,pinched,active,cfg,feedback,draw,vol,fps,hold)); key=cv2.waitKey(1)&255
            if key in (27,ord('q')): break
            try:
                if chr(key) in MODES:
                    mode=chr(key); armed=False; reset(); report('Mode '+MODES[mode]+(' - press A to enable system actions' if mode in SYSTEM else ' - local only'),False)
                elif key==ord('a') and mode in SYSTEM:
                    if not armed and mode in ('2','3'): mac.ready()
                    armed=not armed; reset(); report('Mac actions '+('ENABLED' if armed else 'DISABLED'))
                elif key==ord('t'):
                    if mode=='1': report('VERIFIED current volume '+str(mac.volume_read())+'%')
                    elif mode=='2' and armed: report(mac.test_mouse())
                    else: report('T: volume read or armed mouse test',False)
                elif key==ord('k') and mode=='3' and armed: report(mac.shazam(cfg['shazam']))
                elif key==ord('r'):
                    cfg=load(); draw.color%=len(cfg['drawing']['colors_bgr']); armed=False; reset(); report('Configuration reloaded; Mac disabled')
                elif key==ord('c') and mode=='5': draw.clear(); report('Canvas cleared',False)
                elif key==ord('u') and mode=='5': draw.undo(); report('Undo',False)
                elif key==ord('b') and mode=='5': draw.white=not draw.white; report('Canvas: '+('white' if draw.white else 'camera'),False)
                elif key==ord('s') and mode=='5': report('Saved '+draw.save(np.zeros((h,w,3),np.uint8),cfg,ROOT).name)
                elif key in range(ord('6'),ord('9')+1) and mode=='5': draw.lift(); draw.color=(key-ord('6'))%len(cfg['drawing']['colors_bgr'])
                elif key in (ord('+'),ord('='),ord('-')) and mode=='5': draw.lift(); cfg['drawing']['width']=int(clamp(cfg['drawing']['width']+(1 if key!=ord('-') else -1),1,35))
            except Exception as e: armed=False; report('ERROR '+str(e))
            if cv2.getWindowProperty(window,cv2.WND_PROP_VISIBLE)<1: break
    finally:
        if cap is not None: cap.release()
        if tracker is not None: tracker.close()
        cv2.destroyAllWindows()

if __name__=='__main__':
    main()

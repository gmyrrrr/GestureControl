"""Non-destructive strokes, undo, eraser, PNG export, and virtual cube."""
from pathlib import Path
from datetime import datetime
import math
import cv2
import numpy as np

class Drawing:
    def __init__(self):
        self.strokes=[]; self.active=None; self.color=0; self.white=False
    def lift(self): self.active=None
    def add(self,point,erase,cfg):
        kind=(erase,self.color,int(cfg['width']))
        if self.active is None or self.active[0]!=kind:
            self.active=(kind,[]); self.strokes.append(self.active)
        pts=self.active[1]; p=tuple(map(int,point))
        if not pts or p!=pts[-1]: pts.append(p)
    def undo(self):
        self.lift()
        if self.strokes: self.strokes.pop()
    def clear(self): self.lift(); self.strokes.clear()
    def render(self,frame,cfg,white=None):
        if white is None: white=self.white
        layer=np.zeros_like(frame); mask=np.zeros(frame.shape[:2],np.uint8)
        for (erase,color,width),pts in self.strokes:
            if not pts: continue
            c=(0,0,0) if erase else tuple(cfg['colors_bgr'][color%len(cfg['colors_bgr'])]); m=0 if erase else 255
            width=int(cfg['eraser_width']) if erase else width
            cv2.circle(layer,pts[0],max(1,width//2),c,-1); cv2.circle(mask,pts[0],max(1,width//2),m,-1)
            for a,b in zip(pts,pts[1:]):
                cv2.line(layer,a,b,c,width,cv2.LINE_AA); cv2.line(mask,a,b,m,width,cv2.LINE_AA)
        base=np.full_like(frame,255) if white else frame.copy(); alpha=mask[:,:,None].astype(float)/255
        return (base*(1-alpha)+layer*alpha).astype(np.uint8)
    def save(self,frame,cfg,root):
        folder=root/'drawings'; folder.mkdir(exist_ok=True)
        path=folder/(datetime.now().strftime('drawing_%Y%m%d_%H%M%S_%f')+'.png')
        if not cv2.imwrite(str(path),self.render(frame,cfg,True)): raise OSError('PNG export failed')
        return path

CUBE=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)],float)
EDGES=[(i,j) for i in range(8) for j in range(i+1,8) if np.count_nonzero(CUBE[i]!=CUBE[j])==1]
def cube(frame,center,scale,yaw,pitch,roll):
    c,s=math.cos(yaw),math.sin(yaw); ry=np.array([[c,0,s],[0,1,0],[-s,0,c]])
    c,s=math.cos(pitch),math.sin(pitch); rx=np.array([[1,0,0],[0,c,-s],[0,s,c]])
    c,s=math.cos(roll),math.sin(roll); rz=np.array([[c,-s,0],[s,c,0],[0,0,1]])
    v=CUBE@(rz@rx@ry).T; xy=(v[:,:2]*(scale/(4-v[:,2]))[:,None]+center).astype(int)
    for i,j in EDGES: cv2.line(frame,tuple(xy[i]),tuple(xy[j]),(60,240,255),2,cv2.LINE_AA)
    for p in xy: cv2.circle(frame,tuple(p),4,(255,255,255),-1)

"""Coordinates from panel.rs, evaluated at the actual scale of the 1280x720 QA display."""
import sys, subprocess

def detect(path):
    raw=subprocess.check_output(['convert',path,'-crop','480x220+0+0','+repage','-depth','8','rgb:-'])
    def hit(x,y):
        r,g,b=raw[(480*y+x)*3:(480*y+x)*3+3]
        return abs(r-112)+abs(g-80)+abs(b-146)<22
    for scale in [3,2,4,1,5]:
        if any(sum(hit(i*scale,y) for i in range(7,76))>48 for y in range(39*scale,42*scale)):
            print(scale)
            return
    raise SystemExit(1)

def point(stage,scale):
    x,y=640-135*scale,360-min(185*scale,720-8*scale)/2
    h=min(185*scale,720-8*scale)
    if stage in ('rain','shield'):stage='use'
    if stage in ('slot4','slot8'):
        return (640+(-113+187*(int(stage[-1])-0.5)/9)*scale,720-53*scale)
    return {'menu':(21*scale,32*scale),'tree':(x+34*scale,y+h-12*scale),
            'back':(x+34*scale,y+h-12*scale),
            'slot9':(x+60*scale,y+31*scale+0.9*(h-56*scale)),
            'use':(640+92*scale,720-53*scale)}[stage]

if __name__=='__main__':
    if sys.argv[1]=='detect':detect(sys.argv[2])
    else: print(*map(round,point(sys.argv[1],int(sys.argv[2]))))

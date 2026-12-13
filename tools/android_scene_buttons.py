"""Locate the top title button and verify the local world creation button on the QA AVD."""
import subprocess
import sys

def grey_button(file,x,y):
    rgb=subprocess.check_output(["convert",file,"-crop",f"90x24+{x}+{y}","+repage","-depth","8","rgb:-"])
    assert len(rgb)==90*24*3
    return sum(85<r<160 and max(r,g,b)-min(r,g,b)<=3 for r,g,b in zip(*[iter(rgb)]*3))>1550

if __name__=="__main__":
    kind,file=sys.argv[1:]
    if kind=="title":
        for y in (294,354):
            if grey_button(file,362,y-12):
                print(y)
                break
        else:
            raise SystemExit("title not recognized")
    elif kind!="create" or not grey_button(file,192,657):
        raise SystemExit("local world creation not found")

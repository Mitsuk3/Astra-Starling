from mobile.weather import apply
from pathlib import Path
import sys

if __name__=="__main__":
    apply(*map(Path,sys.argv[1:]))

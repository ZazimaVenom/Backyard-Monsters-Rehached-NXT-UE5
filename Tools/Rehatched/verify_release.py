"""Run offline Rehatched release checks from any working directory.

Use --baseline to compare the original NXT 0.4.3 full-source ZIP.
Use --simulation to also compile and run the longer portable simulation suite.
No Unreal build, graphics device, Windows or live server is involved.
"""
from pathlib import Path
import argparse, subprocess, sys

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
def run(p,*args):
    print('Checking',p.name,flush=True)
    subprocess.run([sys.executable,str(p),*map(str,args)],cwd=TOOLS.parent,check=True)
def main():
    opt=argparse.ArgumentParser(description=__doc__)
    opt.add_argument('--baseline',type=Path)
    opt.add_argument('--simulation',action='store_true')
    args=opt.parse_args()
    if not __debug__:raise RuntimeError('Run without -O to enable assertions')
    if args.baseline:run(HERE/'check_baseline.py',args.baseline.resolve())
    run(TOOLS/'validate_source.py')
    for test in sorted(HERE.glob('check_*.py')):
        if test.name!='check_baseline.py':run(test)
    run(TOOLS/'test_maproom_source.py')
    run(TOOLS/'test_ui_layout_assets.py')
    for name in ['check_automation_overloads.py','check_planet_hud.py','check_planet_widget.py']:
        run(TOOLS/'OfflineValidation'/name)
    if args.simulation:run(TOOLS/'OfflineValidation/run.py','--workers','4')
    print('All selected offline checks passed.',flush=True)
if __name__=='__main__':main()

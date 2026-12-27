"""Prepare exact CAD inputs in a scratch folder. Existing files are only verified."""
from pathlib import Path
import hashlib,sys,io,zipfile
from urllib.request import urlopen
from urllib.parse import quote

import os
folder=Path(sys.argv[1])
folder.mkdir(parents=True,exist_ok=True)
sources={
    'Snail':(None,'aa34d09b8d49ae25517910735d58ffb22954fc1228a8cfdf10bfa287cfbc82e4'),
    'M2006':('RoboMaster M2006 P36直流无刷减速电机.STEP','aa0d85d6a48a4a2091ad80f069bdfc850813542ea67b8ff03af340eb98b44ea6'),
    'M3508':('17348/RoboMaster M3508 P19 Brushless DC Gear Motor .stp','12e62a62c12495210feb74f1272f4d71cffed070fd91a601d646b6c2a6d57087'),
    'GM6020':('17348/RoboMaster GM6020 Brushless DC Motor.step.zip','113b2ea1a8f82d653bcd9183728ae80441249d6229cccb438cafda0398ab2350')
}
for name,(link,expected) in sources.items():
    dest=folder/(name+'.stp')
    if dest.exists():
        data=dest.read_bytes()
    elif link is None:
        data=(Path(os.environ["G_MOTOR_CAD_ROOT"])/'snail/snail_2305_brushless_dc_motor.stp').read_bytes()
    else:
        with urlopen('https://rm-static.djicdn.com/tem/'+quote(link),timeout=75) as stream:
            data=stream.read()
        if link.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                data=z.read(next(p for p in z.namelist() if p.endswith('Brushless DC Motor.STEP')))
    if hashlib.sha256(data).hexdigest()!=expected:
        raise ValueError(f'{name} CAD revision differs. Check part ordering before rebuilding.')
    if not dest.exists():
        dest.write_bytes(data)
    print(name,'OK')

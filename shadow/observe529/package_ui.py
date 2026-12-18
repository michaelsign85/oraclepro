import io
import tarfile
from pathlib import Path
from hashlib import sha256
here=Path(__file__).resolve().parent
web=here.parents[1]/'deployed/dashboard/backend'
dest=here.parents[2]/'quantlab-results/observe529-ui.tar.gz'
with tarfile.open(dest,'w:gz') as archive:
    for source in [here/'Dockerfile',here/'dashboard.sh',here/'extend_quote.py',web/'lab_monitor.py',web/'static/btc-lab.js']:
        data=source.read_bytes().replace(b'\r\n',b'\n')
        info=tarfile.TarInfo(source.name)
        info.mode=0o644
        info.size=len(data)
        archive.addfile(info,io.BytesIO(data))
print(sha256(dest.read_bytes()).hexdigest())

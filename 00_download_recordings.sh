#!/bin/sh
# Downloads public copies of the four PhysioNet sets into raw/ and converts them to data/ (about 3 GB). Needs curl, unzip and the Python packages.
set -e
cd "$(dirname "$0")"
H=https://huggingface.co/datasets
mkdir -p raw/afdb raw/mitdb raw/ltafdb raw/cpsc2021
[ -d data/afdb ] || { curl -fL -C - -o raw/afdb.zip $H/dronefreak/MIT-BIH-Atrial-Fibrillation/resolve/main/original/afdb-1.0.0.zip; unzip -qo raw/afdb.zip -d raw/afdb; python3 data.py afdb; }
[ -d data/mitdb ] || { curl -fL -C - -o raw/mitdb.zip $H/dronefreak/MIT-BIH-Arrhythmia/resolve/main/original/mitdb-1.0.0.zip; unzip -qo raw/mitdb.zip -d raw/mitdb; python3 data.py mitdb; }
[ -d data/ltafdb ] || { python3 -c "
from huggingface_hub import snapshot_download as s; import glob, shutil
p = s('epr-labs/ltafdb', repo_type='dataset', allow_patterns='data/*')
for f in glob.glob(p + '/data/*'): shutil.copy(f, 'raw/ltafdb/')"; python3 data.py ltafdb; }
[ -d data/cpsc2021 ] || { curl -fL -C - -o raw/cpsc.zip "https://zenodo.org/records/6879233/files/afib_regimes.zip?download=1"; unzip -qo raw/cpsc.zip -d raw/cpsc2021; python3 data.py cpsc2021; }

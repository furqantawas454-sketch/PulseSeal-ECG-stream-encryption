#!/bin/sh
# Runs every experiment in order (a few hours on 4 cores).
set -e
cd "$(dirname "$0")"
python3 00_quick_check.py
sh 00_download_recordings.sh
for s in afdb ltafdb cpsc2021; do python3 01_leak.py length $s; done
python3 01_leak.py kind afdb cpsc2021
python3 01_leak.py kind ltafdb
python3 01_leak.py transfer
python3 02_heart_rate.py
for s in afdb ltafdb cpsc2021; do python3 03_scheme.py $s; done
python3 04_after.py
python3 05_loss_and_attacks.py
python3 06_live_quality.py
python3 07_speed.py
python3 08_padding_cost.py
python3 09_figures.py
python3 10_tables.py

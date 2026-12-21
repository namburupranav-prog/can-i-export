#!/bin/sh
# Regenerate examples/ from the tool itself, so the files in the repo are the real output.
set -e
cd "$(dirname "$0")/.."
python3 -m can_i_export 1006 30 20 --to DE > examples/rice-basmati-to-germany.txt
python3 -m can_i_export 0713 20 10 --to US > examples/kabuli-chana-to-united-states.txt
python3 -m can_i_export 8481 80 30 --to AE > examples/valves-to-uae.txt
echo "wrote 3 files in examples/"

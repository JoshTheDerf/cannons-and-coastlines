#!/bin/bash
# slice.sh PLATE.3mf        slices a plate from stack.py for its printer (Snapmaker U1 or Centauri Carbon) and writes PLATE.gcode.3mf beside it
# slice.sh --open PLATE.3mf puts the printer, the filaments and the 0.28 mm settings in the file, so it's ready to open
# --arrange 0 has to stay or the slicer moves the stacks on top of the wipe tower.
[ "$1" = --open ] && { OPEN=1; shift; }
IN=$(realpath "$1"); BASE=${IN%.3mf}; P=$(cat "$BASE.printer"); cd "$(dirname "$0")/$P"
Q=$(cat "$BASE.process" 2>/dev/null || echo process.json)
S=$HOME/Software/Snapmaker_Orca_V2.4.3.AppImage; [ "$P" = centauri ] && S=$HOME/Software/OrcaSlicer_V2.5.3.AppImage
F=$(for f in $(cat "$BASE.heads"); do printf "filament_%s.json;" $f; done); D=$(mktemp -d /tmp/kitslice.XXXX); mkdir -p "$D/data"
[ -n "$OPEN" ] && { GO=; NAME=$(basename "$BASE").project.3mf; } || { GO="--slice 0"; NAME=$(basename "$BASE").gcode.3mf; }
${SLICER:-$S} --datadir "$D/data" --arrange 0 $GO --load-settings "machine.json;$Q" --load-filaments "${F%;}" \
  --allow-newer-file --outputdir "$D" --export-3mf "$NAME" "$IN" > "$BASE.log" 2>&1
[ -f "$D/$NAME" ] && mv "$D/$NAME" "$(dirname "$BASE")/" || { tail -5 "$BASE.log"; cat "$D/result.json"; echo "$BASE didn't slice"; }
rm -rf "$D"

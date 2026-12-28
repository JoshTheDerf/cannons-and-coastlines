#!/usr/bin/env bash
# Turn render_site.py's PNGs into the site's WebPs: pictures.sh IN_DIR
# Takes the faint grey the shadow catcher leaves over the whole frame out, trims, and writes assets/images/site/.
set -euo pipefail
cd "$(dirname "$0")/../.."; out=assets/images/site; mkdir -p "$out"
one() {
    f=$1; n=$(basename "$f" .png); o=assets/images/site/$n.webp; q=82; size=""
    [[ $n == *-* ]] && kind=${n%%-*} || kind=$n
    case $kind in
        step) magick "$f" -define webp:method=6 -quality $q "$o"; return;;
        obl|obr|lol|lor) size=820x;; look) size=700x;; part) size=260x;; knoll) size=1800x1800;;
    esac
    # The floor alpha is what an empty corner has
    a=$(magick "$f" -alpha extract -crop 12x12+4+4 +repage -format '%[fx:maxima*100+0.6]' info:)
    magick "$f" -channel A -level "$a%,100%" +channel -trim +repage -resize "$size>" -define webp:method=6 -define webp:alpha-quality=85 -quality $q "$o"
}
export -f one
find "$1" -name '*.png' -newermt "${SINCE:-2000-01-01}" -print0 | xargs -0 -P 6 -I{} bash -c 'one "$@"' _ {}

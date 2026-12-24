# Bakes all twelve stretches into OUT (about 3 minutes each on two cores): bash tools/art/reflection/bakeall.sh OUT
for k in hall station office library; do for v in 0 1 2; do python "$(dirname "$0")/places.py" "$1" $k $v --samples 40 > "$1/log_$k$v.txt" 2>&1; tail -1 "$1/log_$k$v.txt"; done; done

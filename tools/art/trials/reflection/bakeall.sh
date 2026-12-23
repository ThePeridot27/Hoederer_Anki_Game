# Bakes all nine stretches into OUT (about 3 minutes each on two cores): bash bakeall.sh OUT
for k in hall station office; do for v in 0 1 2; do python places.py "$1" $k $v --samples 40 > "$1/log_$k$v.txt" 2>&1; tail -1 "$1/log_$k$v.txt"; done; done

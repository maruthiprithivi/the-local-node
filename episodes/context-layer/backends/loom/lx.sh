#!/bin/sh
# send a shell snippet to the running dev sandbox, wait for output (dev helper)
d=${LOOM_HOME:-$HOME/loom-bl0211}/out/cmd; n=$(date +%s%N); echo "$1" > $d/$n.sh
for i in $(seq 1 ${2:-120}); do [ -e $d/$n.out ] && grep -q '^rc=' $d/$n.out && { cat $d/$n.out; exit 0; }; sleep 1; done; echo timeout

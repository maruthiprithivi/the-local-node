#!/bin/sh
# dev helper (runs inside sandbox): execute each /out/cmd/N.sh once, write N.out, until /out/cmd/STOP exists
i=0
while [ ! -e /out/cmd/STOP ]; do
  for f in /out/cmd/*.sh; do
    [ -e "$f" ] || continue
    [ -e "${f%.sh}.out" ] && continue
    sh "$f" > "${f%.sh}.out" 2>&1; echo "rc=$?" >> "${f%.sh}.out"
  done; sleep 1
done

#!/usr/bin/env bash
# BL-0211 / Ep2 (Block 2 Loom): one detached chain of three sandboxed arms, one after the other, on one host.
#   1. stale re-run (fixed plan f10b50a)  -> evidence/loom-stale-rerun
#   2. code arm incl. code.ask, probe set B -> evidence/loom-code-rerun
#   3. daily-use arm (HR/IdP + fleet x seeds 7 11 13 17 19 x search/ask) -> evidence/loom-daily
# CPU only (llama.cpp, no GPU), cores 0-15, no network or keys inside bwrap, loopback only. No model service on the host is touched.
# Guards: refuses to start, and refuses to add the next arm, at >=85% load or memory (repro_loom_code.sh exits 3); its watchdog cuts the arm at 95%.
# The chain records job_done / job_failed as its last progress line. Progress: $PROG (one line per event), HEARTBEAT touched every 60 s.
#   LOOM_HOME=$HOME/loom-bl0211 tools/loom_ep2_detached.sh      # prints pid and progress path, returns at once
set -uo pipefail
cd "$(dirname "$0")/.."
EP="${EP:-evidence/ep2-chain-$(date -u +%Y%m%dT%H%M%SZ)}"; mkdir -p "$EP"; EP="$(cd "$EP" && pwd)"; export EP
export LOOM_CPUSET="${LOOM_CPUSET:-0-15}" LLAMA_THREADS="${LLAMA_THREADS:-6}" LOOM_HOME="${LOOM_HOME:-$HOME/loom-bl0211}"
export PROG="$EP/PROGRESS.txt"
setsid nohup bash -c '
  say() { echo "$(TZ=Asia/Singapore date "+%F %T SGT") $*" >> "$PROG"; }
  say "chain start pid=$$ cpuset=$LOOM_CPUSET llama_threads=$LLAMA_THREADS harness=$(cat .harness_commit 2>/dev/null || git rev-parse --short HEAD)"
  ( while sleep 60; do touch "$EP/HEARTBEAT"; done ) & HB=$!
  FAIL=""
  run() { # name inner out
    say "arm $1 start"
    INNER=$2 OUT="$EP/$3" tools/repro_loom_code.sh > "$EP/$1.driver.log" 2>&1; RC=$?
    say "arm $1 end rc=$RC ($(tr "\n" ";" < "$EP/$3/phases.log" 2>/dev/null | tail -c 300))"
    [ $RC -ne 0 ] && FAIL="$FAIL $1:rc$RC"
    return $RC
  }
  run stale stale_inner.sh loom-stale-rerun || true
  [ -z "$FAIL" ] && { run code code_inner.sh loom-code-rerun || true; }
  [ -z "$FAIL" ] && { run daily daily_inner.sh loom-daily || true; }
  kill $HB 2>/dev/null
  if [ -z "$FAIL" ]; then K=job_done; else K=job_failed; fi
  say "chain end $K $FAIL"
' > /dev/null 2>&1 < /dev/null &
echo $! > "$EP/detached.pid"; echo "pid $(cat "$EP/detached.pid") progress $PROG evidence $EP"

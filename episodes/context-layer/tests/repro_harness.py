"""Isolated sandbox for driving tools/repro_redis_cache.sh offline (BL-0214).
EVERY process the repro tests start goes through Sandbox._spawn, which refuses to run unless the environment is isolated: PATH is only the sandbox fake-bin
directory (symlinks to a short whitelist of real tools plus FAKE docker/free/nproc/python3), HOME / XDG_CONFIG_HOME / DOCKER_CONFIG / TMPDIR / HF_HOME are temp dirs, and the
environment is built from scratch (nothing inherited). No test can reach the real Docker, its contexts, or any user config. The repro test modules may not import subprocess
(test_repro_isolation.py enforces that). Process ownership is proven by the sandbox's private FAKE_STATE value in /proc/<pid>/environ, never by process-name matching or a saved PID."""
import hashlib, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SCRIPT = KIT / "tools" / "repro_redis_cache.sh"
SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin"      # fixed lookup for the real tools; the inherited PATH is never consulted
REAL_BASH = shutil.which("bash", path=SYSTEM_PATH)
REAL_PY = sys.executable
TOOLS = ["awk", "basename", "bash", "cat", "cp", "cut", "date", "diff", "dirname", "env", "find", "grep", "head", "ls", "mkdir", "mktemp", "od", "realpath",
         "rm", "sed", "seq", "sha256sum", "sleep", "sort", "tail", "tee", "timeout", "tr", "uname", "wc"]
LOADAVG_FMT = "{:.2f} {:.2f} {:.2f} 1/100 1234\n"
BASE_KEYS = {"PATH", "HOME", "XDG_CONFIG_HOME", "DOCKER_CONFIG", "TMPDIR", "HF_HOME", "PIP_CONFIG_FILE", "LANG", "FAKE_STATE", "FAKE_TOKEN", "LOADAVG_FILE",
             "THERMAL_ROOT", "FAKE_SNAPSHOT", "SNAPSHOT", "MANIFEST", "FAKE_TRIP_LOAD", "GUARD_INTERVAL", "RUN_UNIT", "PORT", "OUT", "VENV", "VENV_ADOPT",
             "BL0214_TEST_HOOKS", "UNIT_ENV_PASS"}

FAKE_DOCKER = r'''#!/usr/bin/env bash
# fake docker: records every call in $FAKE_STATE/docker.log; containers live as files in $FAKE_STATE/ctr-*
S="$FAKE_STATE"; echo "$*" >> "$S/docker.log"; [ "$1" = context ] || echo "${DOCKER_HOST:-UNSET}" >> "$S/hosts.log"
stall() { exec sleep 130.$FAKE_TOKEN; }
arg() { local k=$1; shift; while [ $# -gt 0 ]; do [ "$1" = "$k" ] && { echo "$2"; return; }; shift; done; }
case "$1" in
  context)
    [ "${FAKE_STALL:-}" = context ] && stall
    case "$2" in
      show) echo "${FAKE_CONTEXT:-default}";;
      inspect) echo "${FAKE_ENDPOINT:-unix://$S/fake-docker.sock}";;
    esac;;
  image) [ "$2" = inspect ] && { [ "${FAKE_NO_IMAGE:-0}" = 1 ] && [ ! -e "$S/pulled" ] && exit 1; [ "$3" = redis:8.4.8@sha256:b9e537e7a39419c7cc2da1b359932a69de48a891c91f3fb605e19021148bc0fb ] && { echo arm64; exit 0; }; exit 1; };;
  pull) [ "${FAKE_SLOW:-}" = pull ] && { echo 99.0 99.0 99.0 1/1 1 > "$LOADAVG_FILE"; stall; }; : > "$S/pulled";;
  run)
    name=$(arg --name "$@"); cidf=$(arg --cidfile "$@"); label=$(arg --label "$@"); pub=$(arg -p "$@"); port=${pub#127.0.0.1:}; port=${port%%:*}; rp=$(arg --requirepass "$@")
    label=${label#bl0214-repro-run=}; cid="cid-$name"; printf '%s|%s|%s\n' "$name" "${FAKE_LABEL_OVERRIDE:-$label}" "$port" > "$S/ctr-$cid"; printf %s "$rp" > "$S/pw-$cid"
    [ "${FAKE_STALL:-}" = run_nocid ] && stall
    printf %s "$cid" > "$cidf"
    [ "${FAKE_STALL:-}" = run ] && stall
    if [ -e "$S/port-$port" ] || [ "${FAKE_RUN_FAIL:-0}" = 1 ]; then echo "start failed" >&2; exit 125; fi
    echo "$cid" > "$S/port-$port"; echo "$cid";;
  inspect)
    id=${@: -1}; [ -f "$S/ctr-$id" ] || exit 1; IFS='|' read -r n l p < "$S/ctr-$id"; echo "/$n|$l";;
  rm) id=${@: -1}; [ -f "$S/ctr-$id" ] || exit 1; IFS='|' read -r n l p < "$S/ctr-$id"; [ "$(cat "$S/port-$p" 2>/dev/null)" = "$id" ] && rm -f "$S/port-$p"; rm -f "$S/ctr-$id" "$S/pw-$id";;
  ps) nm=""; lb=""; for a in "$@"; do case "$a" in name=*) nm=${a#name=^}; nm=${nm%\$};; label=*) lb=${a#label=};; esac; done
      for f in "$S"/ctr-*; do [ -f "$f" ] || continue; IFS='|' read -r n l p < "$f"; [ "$n" = "$nm" ] && [ "bl0214-repro-run=$l" = "$lb" ] && echo "${f##*/ctr-}"; done; true;;
  port) id=$2; IFS='|' read -r n l p < "$S/ctr-$id"; [ "${FAKE_PORT_WRONG:-0}" = 1 ] && p=1; echo "127.0.0.1:$p";;
  exec)
    [ "${FAKE_STALL:-}" = exec ] && stall
    cid=""; for a in "$@"; do case "$a" in cid-*) cid=$a;; esac; done
    case "$*" in
      *"set bl0214:identity"*) [ -n "$REDISCLI_AUTH" ] && [ "$REDISCLI_AUTH" = "$(cat "$S/pw-$cid" 2>/dev/null)" ] || { echo "NOAUTH"; exit 0; }; printf %s "${@: -1}" > "$S/identity"; echo OK;;
      *ping*) if [ -n "$REDISCLI_AUTH" ] && [ "$REDISCLI_AUTH" = "$(cat "$S/pw-$cid" 2>/dev/null)" ]; then echo PONG; else echo "NOAUTH Authentication required."; fi;;
      *"info server"*) echo redis_version:8.4.8;;
      *uname*) echo aarch64;;
      *"module list"*) echo search;;
    esac;;
esac
exit 0
'''

FAKE_FREE = r'''#!/usr/bin/env bash
[ -n "${FAKE_FREE_RAW:-}" ] && { printf '%b\n' "$FAKE_FREE_RAW"; exit 0; }
p=${FAKE_MEM_PCT:-10}; [ -f "$FAKE_STATE/mem" ] && p=$(cat "$FAKE_STATE/mem")
echo "              total        used        free      shared  buff/cache   available"
echo "Mem:            1000         500         400           0         100  $((1000 - p * 10))"
'''
FAKE_NPROC = '#!/usr/bin/env bash\n[ -n "${FAKE_NPROC_OUT:-}" ] && { echo "$FAKE_NPROC_OUT"; exit 0; }\necho 10\n'

# stub for the venv python: the script's python steps (pip, pin check, freeze, smoke, unit tests, fetch, live run, compare) are answered here
FAKE_PY = r'''#!/usr/bin/env bash
S="$FAKE_STATE"; all="$*"
sleepy() { exec sleep 130.$FAKE_TOKEN; }
trip() { echo "$FAKE_TRIP_LOAD 1.0 1.0 1/1 1" > "$LOADAVG_FILE"; sleepy; }
case "$all" in
  *"-m venv"*) d=${all##*-m venv }; mkdir -p "$d/bin"; cp "$0" "$d/bin/python"; exit 0;;
  *"-m pip"*) [ "${FAKE_SLOW:-}" = pip ] && trip; exit ${FAKE_PIP_RC:-0};;
  *pin_check*) [ "${FAKE_PIN_BAD:-0}" = 1 ] && exit 1; exit 0;;
  *snapshot_download*) [ "${FAKE_SLOW:-}" = fetch ] && trip; echo "$FAKE_SNAPSHOT"; exit 0;;
  *--help*) exit 0;;
  *importlib.metadata*) echo "redis==8.2.0"; exit 0;;
  *unittest*) [ -n "${FAKE_DUMP_UNIT_ENV:-}" ] && env > "$FAKE_DUMP_UNIT_ENV"; [ "${FAKE_SLOW:-}" = unit ] && trip; [ "${FAKE_UNIT_RC:-0}" = 0 ] && { echo "Ran 1 test"; echo OK; }; exit ${FAKE_UNIT_RC:-0};;
  *rcache_compare*) echo "verdict (tolerance 0): PASS"; exit 0;;
  *rcache_live*)
    { echo "URL=$CTXLAYER_REDIS_URL"; echo "IDENT=$CTXLAYER_REDIS_IDENTITY"; echo "IDKEY=$(cat "$S/identity" 2>/dev/null || echo MISSING)"; } > "$S/worker.env"
    : > "$S/worker.started"
    case "${FAKE_WORKER:-ok}" in
      ok) exit 0;;
      fail) exit 1;;
      idle) sleepy;;
      child) sleep 130.$FAKE_TOKEN & wait;;
      leader_exits) (trap '' TERM; exec sleep 130.$FAKE_TOKEN) & trap 'exit 0' TERM; wait;;
      ignore_term) trap '' TERM; sleep 130.$FAKE_TOKEN;;
      set_load) sleep 0.7; echo "$FAKE_NEWLOAD 1.0 1.0 1/1 1" > "$LOADAVG_FILE"; sleep 3; exit 0;;
      set_mem) sleep 0.7; echo "$FAKE_NEWMEM" > "$S/mem"; sleep 3; exit 0;;
      set_temp) sleep 0.7; echo "$FAKE_NEWTEMP" > "$THERMAL_ROOT/thermal_zone0/temp"; sleep 3; exit 0;;
    esac;;
esac
exit 0
'''


class Sandbox:
    def __init__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="repro-sbx-"))
        self.bin = self.tmp / "fakebin"; self.state = self.tmp / "state"; self.home = self.tmp / "home"
        for d in (self.bin, self.state, self.home, self.tmp / "tmp"):
            d.mkdir()
        for t in TOOLS:
            real = shutil.which(t, path=SYSTEM_PATH)
            if real:
                (self.bin / t).symlink_to(real)
        for name, body in (("docker", FAKE_DOCKER), ("free", FAKE_FREE), ("nproc", FAKE_NPROC), ("python3", FAKE_PY)):
            p = self.bin / name; p.write_text(body); p.chmod(0o755)
        self.token = str(int.from_bytes(os.urandom(6), "big") + 10**14)          # 15 digits: a unique, unguessable sleep argument
        self.loadavg = self.tmp / "loadavg"; self.set_load(1.0)
        self.thermal = self.tmp / "thermal"; self.zone("thermal_zone0", 40000)
        self.snapshot = self.tmp / "snap" / "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"; self.snapshot.mkdir(parents=True)
        (self.snapshot / "config.json").write_text("{}"); (self.snapshot / "model.bin").write_text("weights")
        self.manifest = self.tmp / "manifest.sha256"; self.write_manifest()
        self.procs = []; self.explicit = set()

    def write_manifest(self):
        lines = [f"{hashlib.sha256((self.snapshot / n).read_bytes()).hexdigest()}  {n}" for n in ("config.json", "model.bin")]
        self.manifest.write_text("\n".join(lines) + "\n")

    def set_load(self, pct_of_10_cpus):
        self.loadavg.write_text(LOADAVG_FMT.format(pct_of_10_cpus / 10.0, 1.0, 1.0))

    def zone(self, name, milli_c=None):
        z = self.thermal / name; z.mkdir(parents=True, exist_ok=True)
        if milli_c is not None:
            (z / "temp").write_text(str(milli_c))
        return z

    def env(self, **extra):
        e = {"PATH": str(self.bin), "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home / ".config"), "DOCKER_CONFIG": str(self.home / ".docker"),
             "TMPDIR": str(self.tmp / "tmp"), "HF_HOME": str(self.home / "hf"), "PIP_CONFIG_FILE": "/dev/null", "LANG": "C",
             "FAKE_STATE": str(self.state), "FAKE_TOKEN": self.token, "LOADAVG_FILE": str(self.loadavg), "THERMAL_ROOT": str(self.thermal),
             "FAKE_SNAPSHOT": str(self.snapshot), "SNAPSHOT": str(self.snapshot), "MANIFEST": str(self.manifest), "FAKE_TRIP_LOAD": "9.9",
             "GUARD_INTERVAL": "1", "RUN_UNIT": "0", "PORT": "56379", "OUT": str(self.tmp / "out"), "VENV": str(self.tmp / "venv"), "VENV_ADOPT": "0",
             "BL0214_TEST_HOOKS": "1", "UNIT_ENV_PASS": "FAKE_STATE FAKE_TOKEN LOADAVG_FILE FAKE_TRIP_LOAD FAKE_SLOW FAKE_UNIT_RC FAKE_DUMP_UNIT_ENV"}
        e.update({k: str(v) for k, v in extra.items()})
        self.explicit |= set(extra)
        return e

    def assert_isolated(self, e):
        assert e.get("PATH") == str(self.bin), f"PATH is not the sandbox fake bin: {e.get('PATH')}"
        for k in ("HOME", "XDG_CONFIG_HOME", "DOCKER_CONFIG", "TMPDIR", "HF_HOME"):
            assert str(e.get(k, "")).startswith(str(self.tmp)), f"{k} is not under the sandbox: {e.get(k)}"
        stray = set(e) - BASE_KEYS - self.explicit
        assert not stray, f"environment keys that are neither sandbox base nor explicitly passed: {sorted(stray)}"

    def _spawn(self, argv, env, **kw):
        """The ONLY place a repro test starts a process."""
        self.assert_isolated(env)
        p = subprocess.Popen(argv, cwd=KIT, env=env, stdout=kw.pop("stdout", subprocess.PIPE), stderr=kw.pop("stderr", subprocess.STDOUT), text=True, **kw)
        self.procs.append(p); return p

    def start(self, **extra):
        return self._spawn([REAL_BASH, str(SCRIPT)], self.env(**extra))

    def run(self, timeout=90, **extra):
        p = self.start(**extra)
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out

    def probe(self, shell_snippet, timeout=30):
        """Run a bash snippet in the sandbox env (used by the isolation test)."""
        p = self._spawn([REAL_BASH, "-c", shell_snippet], self.env())
        out, _ = p.communicate(timeout=timeout); return out

    def run_py(self, args, timeout=60, **extra):
        """Run the REAL python on a kit tool with the isolated env (PYTHONPATH unset, temp HOME)."""
        p = self._spawn([REAL_PY, *map(str, args)], self.env(**extra), stderr=subprocess.PIPE)
        out, err = p.communicate(timeout=timeout); return p.returncode, out, err

    def docker_log(self):
        f = self.state / "docker.log"
        return f.read_text().splitlines() if f.exists() else []

    def containers(self):
        return [f.name for f in self.state.glob("ctr-*")]

    def _owned(self):
        """pids of processes started inside this sandbox: their environment carries our private FAKE_STATE value."""
        mark = f"FAKE_STATE={self.state}".encode(); out = []
        for d in os.listdir("/proc"):
            if not d.isdigit() or int(d) == os.getpid():
                continue
            try:
                env = Path(f"/proc/{d}/environ").read_bytes().split(b"\0")
                if mark in env:
                    out.append((int(d), Path(f"/proc/{d}/cmdline").read_bytes().split(b"\0"), Path(f"/proc/{d}/stat").read_text().rsplit(") ", 1)[1][0]))
            except (OSError, IndexError):
                pass
        return out

    def worker_alive(self):
        want = f"130.{self.token}".encode()
        return any(want in cmd and st != "Z" for _, cmd, st in self._owned())

    def wait_for(self, name, timeout=30):
        t = time.time() + timeout
        while time.time() < t:
            if (self.state / name).exists():
                return True
            time.sleep(0.1)
        return False

    def spawn_bystander(self):
        """A process whose command line mentions the worker script name; it is NOT in our environment tree and must survive our cleanup."""
        token = str(int.from_bytes(os.urandom(6), "big") + 2 * 10**14)
        e = {"PATH": str(self.bin), "HOME": str(self.home), "XDG_CONFIG_HOME": str(self.home), "DOCKER_CONFIG": str(self.home), "TMPDIR": str(self.tmp), "HF_HOME": str(self.home)}
        return self._spawn([REAL_BASH, "-c", f"exec -a 'tools/rcache_live.py bystander' sleep 140.{token}"], e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def cleanup(self):
        for pid, _, _ in self._owned():
            try:
                os.kill(pid, 9)
            except OSError:
                pass
        for p in self.procs:
            try:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=10)
                if p.stdout:
                    p.stdout.close()
                if p.stderr:
                    p.stderr.close()
            except (OSError, subprocess.TimeoutExpired):
                pass
        shutil.rmtree(self.tmp, ignore_errors=True)

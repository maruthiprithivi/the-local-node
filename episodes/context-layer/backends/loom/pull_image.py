#!/usr/bin/env python3
"""Anonymous registry pull -> unpacked rootfs dir (no docker, no root). usage: pull_image.py REGISTRY REPO TAG OUTDIR"""
import json, sys, os, urllib.parse, tarfile, urllib.request, hashlib, io, subprocess
reg, repo, tag, out = sys.argv[1:5]
class _NoAuthRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        n = super().redirect_request(req, fp, code, msg, headers, newurl)
        if n is not None and urllib.parse.urlparse(newurl).netloc != urllib.parse.urlparse(req.full_url).netloc:
            n.remove_header("Authorization")  # CDNs reject a bearer token meant for the registry (HTTP 400)
        return n
_opener = urllib.request.build_opener(_NoAuthRedirect)
def get(url, hdr=None, tok=None, raw=False):
    h = dict(hdr or {})
    if tok: h["Authorization"] = "Bearer " + tok
    r = _opener.open(urllib.request.Request(url, headers=h), timeout=60)
    return r if raw else json.load(r)
if reg == "ghcr.io":
    tok = get(f"https://ghcr.io/token?scope=repository:{repo}:pull&service=ghcr.io")["token"]; base = f"https://ghcr.io/v2/{repo}"
else:
    tok = get(f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull")["token"]; base = f"https://registry-1.docker.io/v2/{repo}"
acc = "application/vnd.oci.image.index.v1+json,application/vnd.docker.distribution.manifest.list.v2+json,application/vnd.oci.image.manifest.v1+json,application/vnd.docker.distribution.manifest.v2+json"
m = get(f"{base}/manifests/{tag}", {"Accept": acc}, tok)
if "manifests" in m:
    d = [x for x in m["manifests"] if x.get("platform", {}).get("architecture") == "amd64" and x["platform"]["os"] == "linux"][0]["digest"]
    print("index digest -> amd64 manifest", d); m = get(f"{base}/manifests/{d}", {"Accept": acc}, tok); mdig = d
cfg = get(f"{base}/blobs/{m['config']['digest']}", None, tok)
os.makedirs(out, exist_ok=True)
json.dump(cfg, open(os.path.join(out, "..", os.path.basename(out) + ".config.json"), "w"), indent=1)
for l in m["layers"]:
    dg = l["digest"]; print("layer", dg[:19], l["size"], flush=True)
    r = get(f"{base}/blobs/{dg}", None, tok, raw=True)
    with tarfile.open(fileobj=r, mode="r|*") as t:
        for ti in t:
            name = ti.name.lstrip("./")
            b = os.path.basename(name); dn = os.path.dirname(name)
            if b == ".wh..wh..opq":
                p = os.path.join(out, dn)
                if os.path.isdir(p): subprocess.run(["rm", "-rf", p]); os.makedirs(p)
                continue
            if b.startswith(".wh."):
                subprocess.run(["rm", "-rf", os.path.join(out, dn, b[4:])]); continue
            if ti.isdev() or ti.isfifo(): continue
            ti.name = name; ti.mode |= 0o200 | (0o100 if ti.isdir() else 0)
            ti.uid = ti.gid = 0; ti.uname = ti.gname = ""
            p = os.path.join(out, name)
            if os.path.lexists(p) and not os.path.isdir(p): os.unlink(p)
            try: t.extract(ti, out, filter="tar")
            except Exception as e: print("skip", name, e)
print("done", out)

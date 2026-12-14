# Scrub notes

The kit and results here were copied from the benchmark host after the 11 Dec 2026 rerun and scrubbed before publication: a secret scan, then a manual search for host names, private addresses, home-directory paths, user names, internal tool, agent and ticket names, and product names.

## Results: byte-for-byte as run

Everything under `evidence/` is exactly what the run produced, and each file's SHA-256 matched the hashes recorded on the benchmark host on 13 Dec 2026. The only files left out are the per-sample guard log and the per-engine `server.log` files. The guard log is skipped by the repository's ignore rule for log files; the server logs are not cited, are large and carry host details. The scan found nothing in these files that needed changing. The author line "Maruthi Prithivirajan" and the repository URL inside `run2.jsonl` and `workload.jsonl` come from this public repository, which the replay reads as tool output; they are part of the pinned prompts and were left alone.

## Kit: 11 files changed after the run

The kit was copied as it was when the run started (the amended kit; its `SHA256SUMS` hash is `e0b998deedf18ef7...`, recorded in `evidence/kit-SHA256SUMS`, which is left as-run). 11 files were then edited for publication, so `SHA256SUMS` in this folder was regenerated over the same 41 entries. The other 30 entries are unchanged, and `run_all.sh` and the benchmark logic were not touched.

| file | as-run SHA-256 | published SHA-256 | change |
|---|---|---|---|
| `AMENDMENT-20261211.md` | 8005f2b93a0c34c34e91872413b72dbe3440b17ea0daf4900f9627b06ffadbbe | 1c56ac5227ee0322e2755de9468ff662c3eaf707831fb05d7908585420a1db19 | removed the author tag; first person for who raised the cap; internal name of the resident server renamed and explained |
| `PREREG.md` | 73f05552f743b97e7e4c5f1b751539f4f0e0ec5f14c8b97bd161e0abdd09eb73 | b639cbf89b2aff8db64e8efe681dacef5370afe386d62a19ac2bb34d05eab443 | internal evaluation-standard document name replaced by "evaluation standard" and one "section 5" parenthetical dropped; named person replaced by "the repo owner"; "team" and a host remark neutralised; the "first attempt stays in the results" line now points to RESULTS.md, validity note 1; a dated publication note added under "Amendments" (the original text of section 6 and the checklist is kept) |
| `README.md` | 95c64533b21bc2f1384d719973c2cde800ce3b0c24da3a3c19bfa99e1ed1e673 | 56bd28060086f0f235791045b9251bcf4284f1e8113433939a8b2d6b7a81f68e | "Not run yet" replaced by a pointer to RESULTS.md and evidence/; "booked slot" wording removed; an at-your-own-risk notice added at the top |
| `cleanup.sh` | 17b37ce020ed274f675534723a2ab60e0346ef7ee5baaac624bd03c2ee84d772 | 400f26254b3993d8e07a8b9f7f9020642dba92b8762d15c303e5d22d176e1bf9 | comment and default path: internal resident-server name and bench directory name neutralised; "other teams' containers" reworded |
| `guard.sh` | be93634e03adb2911d06f1c65d6ea57fff1e70b9e5f679d4f606a8dee03c1b65 | 6578ddba6a5799b5ebece90cb69d5c00fc11b04b61f5af3862056d41459ee9ad | comment only: approval wording removed from the throttle-bit description |
| `ladder.py` | f5ace935a14b2c132e6ee68383449671e1f8ce157ef3b75a999945da94504015 | 16068b87f84f41c7185229a6ef0e665dc841905e9710480f1a6b3a4f5baf83fe | docstring: internal evaluation-standard document name replaced |
| `launch/common.sh` | b1ce2434e3c6be26338cf7891fb9285ae9597d9ad0c3980766eade2288d925ff | cc83a39baf9c6181e279b0d2de8eed3b654b92042aae0de39c03cef40bc6b3ba | comments (author tag, host name, named person removed); resident-server name and bench directory name in default paths and log text neutralised. No command, flag or digest changed |
| `prep_copy_sglang_image.sh` | 4f6b45c8ba448e5b4a9900fa054a84a922e4fca750009bc9c563a41a61e3b1ea | fa746abf3b685178cedf32c87b057a42cc0fa3da4d117e2d36981c218a019745 | bench directory name in a default path neutralised; approval wording removed from a comment |
| `run_all.sh` | a4bde4dde65416aae9efb3bc5dbac3a20a7c1f5131784c6f20bcbe5b90d1e5b0 | 9332a53925e1393d1e23a11f6263e650fc3683b75b272896be8fa109dfcc83f4 | comment only: approval wording replaced by "started manually, refuses to start without a deadline"; an at-your-own-risk notice added to the header comment |
| `summarize.sh` | 2f53491809aa09968067611528aa1ed3263b04783b1f37b3cd2a31110dd18053 | ab14d54e21305dc12d801330b4a031c3a33150ef9997c71c0316ca13b102d96b | bench directory name in a default path neutralised |
| `tests/test_orchestration.py` | 0626ccb9e31a5d070c2f78ae16e2670d0eaaa8ec1dafa6432623ddcb2b1a3cf9 | 994039747b06e20bfca12925ff9d81370f0e8565c98dbddec4bd79fd528381b4 | one assertion on an internal tool name dropped; resident-server name neutralised in the other |

After the edits the 47 offline kit tests pass (2 skipped), `bash -n` passes on every script and every `.py` file parses.

## Added after the run, outside the checksummed kit

- An at-your-own-risk notice at the top of `RESULTS.md` (not in the kit checksums), and a one-line notice in the repository root `README.md` (the repository has no LICENSE file and no as-is wording).

## Left in on purpose

- `workload.jsonl` is a pinned prompt file (its hash fixes the rendered prompts), so it was not edited. It carries over some wording from the scripted replay: line 11 has an authored assistant reply saying the leak check lists no explicit check for model file names or home directories, and lines 2 and 17 hold public-repository tool output with the author name and repository URL.
- `BL-0031` in file names, a directory name (`baseline-bl0031/`), script names and a few comments: an opaque label for the 14 Nov 2026 run in the parent folder. Renaming would change hashed files and file names the results refer to.
- `bench.slice`, `bench-memguard`, `earlyoom` and `127.0.0.1:8000`: precondition names and a loopback address the launch scripts check. The same strings are already in the parent folder's published scripts.

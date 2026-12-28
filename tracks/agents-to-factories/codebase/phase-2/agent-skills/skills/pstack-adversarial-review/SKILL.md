---
name: pstack-adversarial-review
description: Deep engineering review before shipping. Inspired by Poteto's PStack (poteto/plugins/pstack).
---
# PStack Adversarial Review

1. State the exact invariant the code must satisfy.
2. Check boundary inputs (empty string, special characters, repeated delimiters).
3. Verify zero silent fallbacks and confirm every test asserts behavior, not implementation trivia.
4. Approve only when the smallest, cleanest fix passes all checks.

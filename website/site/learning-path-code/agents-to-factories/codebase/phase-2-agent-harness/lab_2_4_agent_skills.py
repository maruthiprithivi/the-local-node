"""Lab 2.4: Dynamic Agent Skills Loader (SKILL.md progressive disclosure).

Demonstrates how to load reusable engineering skills (such as Poteto's PStack
and Matt Pocock's Skills For Real Engineers) inside your own agent harness
without stuffing every instruction into the system prompt up front.

Run offline:  python phase-2-agent-harness/lab_2_4_agent_skills.py --mock
Run live:     DEEPSEEK_API_KEY=... python phase-2-agent-harness/lab_2_4_agent_skills.py --provider deepseek
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.llm import get_model, schema, text, tool  # noqa: E402

SKILLS_DIR = Path(__file__).resolve().parent / "skills"


def parse_skill_frontmatter(skill_md: Path) -> dict:
    """Read only name + description from YAML frontmatter for low-token discovery."""
    raw = skill_md.read_text(encoding="utf-8")
    meta = {"name": skill_md.parent.name, "description": "", "path": str(skill_md)}
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip()
            meta["body"] = parts[2].strip()
            return meta
    meta["body"] = raw.strip()
    return meta


def discover_skills(root: Path = SKILLS_DIR) -> dict[str, dict]:
    """Scan skills/*/SKILL.md and return metadata keyed by skill name."""
    catalog = {}
    for md in sorted(root.glob("*/SKILL.md")):
        info = parse_skill_frontmatter(md)
        catalog[info["name"]] = info
    return catalog


CATALOG = discover_skills()


def load_skill(name: str) -> str:
    """Tool: progressive disclosure. Loads full SKILL.md only when the agent asks."""
    if name not in CATALOG:
        return f"ERROR: unknown skill {name!r}. Available: {sorted(CATALOG)}"
    return CATALOG[name]["body"]


SCHEMAS = [
    schema(
        "load_skill",
        "Load the full SKILL.md instructions for a named skill from the catalog.",
        {"name": {"type": "string"}},
        ["name"],
    )
]

MOCK_SCRIPT = [
    tool("load_skill", {"name": "matt-pocock-tdd"}, "call_1"),
    tool("load_skill", {"name": "pstack-adversarial-review"}, "call_2"),
    text(
        "Applied matt-pocock-tdd (red-green-refactor vertical slice) and "
        "pstack-adversarial-review (boundary invariant check). Ready to ship."
    ),
]


def run(task: str) -> str:
    # Step 1: Put ONLY the compact catalog (name + description) in the system prompt.
    catalog_lines = [f"- {name}: {info['description']}" for name, info in CATALOG.items()]
    system_prompt = (
        "You are a coding agent with dynamic skills. Load a skill with load_skill(name) "
        "only when it matches the task.\nAvailable skills:\n" + "\n".join(catalog_lines)
    )
    print(f"[skills] discovered {len(CATALOG)} skills: {sorted(CATALOG)}")
    model = get_model(MOCK_SCRIPT)
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": task}]

    for step in range(1, 6):
        reply = model.complete(messages, SCHEMAS)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            body = load_skill(**call.arguments)
            print(f"[step {step}] loaded skill '{call.arguments.get('name')}' ({len(body)} chars)")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": body})
    return "Stopped."


if __name__ == "__main__":
    # TWEAK & TEST: drop any real SKILL.md from github.com/mattpocock/skills or
    # github.com/poteto/plugins/tree/main/pstack into skills/<name>/SKILL.md and re-run.
    print("Answer:", run("Build and review a slugify function using TDD and adversarial review."))

"""Lab 3.1: Subagents and handoffs.

Run:  python phase-3-multi-agent/lab_3_1_subagents_handoffs.py --mock
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, schema, text, tool  # noqa: E402

GLOSSARY = {"harness": "the code around a model: loop, tools, memory, permissions",
            "handoff": "passing control of the conversation to another agent"}


def lookup(term: str) -> str:
    return GLOSSARY.get(term.lower(), "not in glossary")


def agent_loop(model, system: str, task: str, tools: dict, schemas: list, max_steps: int = 5) -> str:
    """One generic loop. Every agent in this lab is this function with different inputs."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model.complete(messages, schemas)
        messages.append(reply.as_message())
        if not reply.tool_calls:
            return reply.content or ""
        for call in reply.tool_calls:
            if call.name == "transfer_to_writer":          # HANDOFF: control leaves this agent
                return "HANDOFF:" + call.arguments.get("notes", "")
            result = tools[call.name](call.arguments, model)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": str(result)})
    return "Stopped."


def research_subagent(args: dict, _parent_model) -> str:
    """SUBAGENT AS A TOOL: runs its own loop with its own prompt and tools, returns text."""
    sub_model = MockModel([tool("lookup", {"term": "harness"}), text("A harness is the code around a model.")]) \
        if mock_enabled() else get_model([])
    print("   [subagent:researcher] started with a fresh message list")
    out = agent_loop(sub_model, "You are a researcher. Use lookup.", args["question"],
                     {"lookup": lambda a, m: lookup(a["term"])},
                     [schema("lookup", "Look up a term.", {"term": {"type": "string"}}, ["term"])])
    print("   [subagent:researcher] returned:", out)
    return out


def writer_agent(notes: str) -> str:
    model = MockModel([text("Harness, in plain words: the car around the engine. It is the loop, tools and memory around a model.")]) \
        if mock_enabled() else get_model([])
    print("   [agent:writer] took over the conversation")
    return agent_loop(model, "You are a writer. Explain simply.", notes, {}, [])


PARENT_SCHEMAS = [
    schema("research", "Ask the researcher subagent a question.", {"question": {"type": "string"}}, ["question"]),
    schema("transfer_to_writer", "Hand the conversation to the writer.", {"notes": {"type": "string"}}, ["notes"]),
]
MOCK_PARENT = [tool("research", {"question": "What is a harness?"}),
               tool("transfer_to_writer", {"notes": "A harness is the code around a model."})]


def run(question: str) -> str:
    parent = get_model(MOCK_PARENT)
    print("[agent:triage] started")
    out = agent_loop(parent, "You triage. Research first, then hand off to the writer.", question,
                     {"research": research_subagent}, PARENT_SCHEMAS)
    if out.startswith("HANDOFF:"):
        # TWEAK & TEST: return the research notes directly here instead of handing off.
        return writer_agent(out[len("HANDOFF:"):])
    return out


if __name__ == "__main__":
    print("Final:", run("Explain what an agent harness is."))

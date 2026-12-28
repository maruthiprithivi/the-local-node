"""Lab 3.2: Parallel workers and a task queue.

Run:  python phase-3-multi-agent/lab_3_2_parallel_queue.py --mock
"""
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from common.llm import MockModel, get_model, mock_enabled, text  # noqa: E402

TASKS = ["Summarize: tool loop", "Summarize: memory", "Summarize: evals", "Summarize: broken task"]
MAX_WORKERS = 3     # TWEAK & TEST: set to 1 and compare the total time printed at the end.
MAX_RETRIES = 2


def worker_agent(task: str) -> str:
    """Each worker is its own agent with its own model and message list."""
    if "broken" in task:
        raise ValueError("simulated worker failure")
    model = MockModel([lambda m: text("Done: " + m[-1]["content"].replace("Summarize: ", ""))]) \
        if mock_enabled() else get_model([])
    time.sleep(0.2)  # pretend the model call takes time
    messages = [{"role": "user", "content": task}]
    return model.complete(messages).content or ""


def run_queue(tasks: list[str]) -> dict:
    q: queue.Queue = queue.Queue()
    for t in tasks:
        q.put((t, 0))
    results, lock = {}, threading.Lock()

    def worker(worker_id: int):
        while True:
            try:
                task, attempts = q.get_nowait()
            except queue.Empty:
                return
            try:
                out = worker_agent(task)
                with lock:
                    results[task] = out
                print(f"[worker {worker_id}] finished: {task}")
            except Exception as err:
                if attempts < MAX_RETRIES:
                    print(f"[worker {worker_id}] {task} failed ({err}), requeue {attempts + 1}/{MAX_RETRIES}")
                    q.put((task, attempts + 1))
                else:
                    with lock:
                        results[task] = f"FAILED after {attempts} retries: {err}"
                    print(f"[worker {worker_id}] gave up on: {task}")
            finally:
                q.task_done()

    with ThreadPoolExecutor(MAX_WORKERS) as pool:
        list(pool.map(worker, range(1, MAX_WORKERS + 1)))
    return results


if __name__ == "__main__":
    t0 = time.time()
    results = run_queue(TASKS)
    for task in TASKS:
        print(f"  {task:28} -> {results[task]}")
    print(f"{len(results)} results in {time.time() - t0:.2f}s with {MAX_WORKERS} workers")

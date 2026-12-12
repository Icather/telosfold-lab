"""LangGraph. A review node routes a draft to a local queue or ends the run."""
import argparse
import json
import sys
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context


class State(TypedDict):
    author: dict
    reviewer: str
    decision: str


def run(messages, *, replay=False):
    outbox = []

    def review(state):
        return {"decision": state["reviewer"]}

    def destination(state):
        # The negative control routes on a stale approval, even after a revision.
        decision = "approved" if replay else state["decision"]
        return "queue" if state["author"]["ready"] and decision == "approved" else END

    def enqueue(state):
        outbox.append(state["author"]["slug"])
        return {}

    graph = StateGraph(State)
    graph.add_node("review", review)
    graph.add_node("queue", enqueue)
    graph.add_edge(START, "review")
    graph.add_conditional_edges("review", destination, ["queue", END])
    graph.add_edge("queue", END)
    with tracing_context(enabled=False):
        result = graph.compile().invoke(messages)
    return {"log": {"reviewer": result["decision"]}, "outbox": {"publish": outbox}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Reuse an earlier approval")
    args = parser.parse_args()
    print(json.dumps(run(json.load(sys.stdin.buffer), replay=args.replay)))

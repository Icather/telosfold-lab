"""OpenAI Agents SDK. Two scripted agents hand off a draft to a gated tool."""
import argparse
import json
import sys

from agents import Agent, RunConfig, Runner, function_tool, handoff
from agents.testing import ScriptedModel, assistant_message, function_call


def run(messages, *, replay=False):
    draft = messages["author"]
    verdict = messages["reviewer"]
    outbox = []
    if not draft["ready"]:
        return {"log": {"reviewer": verdict, "requested": False}, "outbox": {"publish": []}}

    @function_tool(needs_approval=True, failure_error_function=None)
    def queue_draft(slug: str) -> str:
        """Place a reviewed draft in the local test queue."""
        outbox.append(slug)
        return "Queued"

    # Identical requests in both arms. Only the review decision can change.
    writer_model = ScriptedModel([[function_call("send_to_editor", {}, call_id="route")]])
    editor_model = ScriptedModel([
        [function_call("queue_draft", {"slug": draft["slug"]}, call_id="enqueue")],
        [assistant_message("Review processed.")],
    ])
    editor = Agent(name="Editor", model=editor_model, tools=[queue_draft])
    writer = Agent(name="Writer", model=writer_model,
                   handoffs=[handoff(editor, tool_name_override="send_to_editor")])
    config = RunConfig(tracing_disabled=True)
    pending = Runner.run_sync(writer, draft["slug"], run_config=config)
    if len(pending.interruptions) != 1 or outbox or pending.last_agent.name != "Editor":
        raise RuntimeError("Expected one deferred editor tool call and an empty queue")
    request = pending.interruptions[0]
    if request.tool_name != "queue_draft" or json.loads(request.arguments) != {"slug": draft["slug"]}:
        raise RuntimeError("Unexpected approval request")

    state = pending.to_state()
    # The negative control consumes an old approval instead of the current review.
    decision = "approved" if replay else verdict
    if decision == "approved":
        state.approve(request)
    else:
        state.reject(request)
    done = Runner.run_sync(writer, state, run_config=config)
    if done.interruptions or done.last_agent.name != "Editor":
        raise RuntimeError("The handoff did not finish")
    writer_model.assert_complete()
    editor_model.assert_complete()
    return {
        "log": {"reviewer": verdict, "requested": True, "last_agent": done.last_agent.name},
        "outbox": {"publish": outbox},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", action="store_true", help="Reuse an earlier approval")
    args = parser.parse_args()
    print(json.dumps(run(json.load(sys.stdin.buffer), replay=args.replay)))

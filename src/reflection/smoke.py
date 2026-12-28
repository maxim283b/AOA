"""Exercise both archived controllers against pinned upstream code and synthetic I/O."""

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parents[1] / "third_party/reflection"
TASK = "Return the sum of two integers."
PROPOSAL = "```\nCheck both operands.\n```"


def check_sources(root, install):
    for name, spec in json.loads((HERE / "sources.json").read_text()).items():
        path = root / name
        if install and not path.exists():
            subprocess.run(["git", "init", "-q", path], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    path,
                    "fetch",
                    "--depth=1",
                    spec["repository"],
                    spec["commit"],
                ],
                check=True,
            )
            subprocess.run(
                ["git", "-C", path, "checkout", "-q", "--detach", spec["commit"]],
                check=True,
            )
        files = spec["files"]
        if isinstance(files, str):
            files = json.loads((HERE / files).read_text())
        for filename, digest in files.items():
            if hashlib.sha256((path / filename).read_bytes()).hexdigest() != digest:
                raise ValueError(
                    f"Source differs from recorded version: {name}/{filename}"
                )


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem + "_archive", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def result(task, score):
    return {
        "task_id": task,
        "valid_evaluation": True,
        "agent_cleanup_verified": True,
        "score": score,
        "interactions": [{"task_prompt": TASK}],
        "validation_rationale": "test",
    }


def first_series(root):
    queue = load(root / "queue46.py")
    for method in queue.methods:
        folder = root / "runs/swe/0" / method
        phases = [("first", 0)] if method == "ace" else [("first", 0), ("revised", 1)]
        for phase, score in phases:
            queue.save(
                folder / phase / "result.json", result(queue.tasks["swe"][0], score)
            )
        prompts = []

        def reply(path, prompt, prompts=prompts):
            prompts.append(path.stem)
            answer = {
                "plan": "Check both operands.",
                "proposal": PROPOSAL,
                "reflector": "{}",
                "curator": '{"operations": []}',
            }[path.stem]
            queue.save(path, {"answer": answer})
            return answer

        queue.ask = reply
        # The first controller replaces both ACE transports at module scope.
        with (
            patch.object(queue.reflector, "timed_llm_call", None),
            patch.object(queue.curator, "timed_llm_call", None),
        ):
            state = queue.step(
                "swe", 0, method, queue.ACE._initialize_empty_playbook(None)
            )
        assert state["reflection"] and state["score"] == 0
        assert (
            prompts
            == {
                "ace": ["reflector", "curator"],
                "gepa": ["proposal"],
                "reflexion": ["plan"],
            }[method]
        )
        if method != "ace":
            assert state["revised"] == 1
            assert (
                "Check both operands."
                in (folder / "revised/instructions.md").read_text()
            )


def second_series(root):
    ace = load(root / "repeat2/ace.py")
    ace.check = lambda: None
    ace.question = lambda *args: TASK
    case = ace.Run("swe", ace.order("swe")[0])

    def response(text, score=None):
        return {
            "content": text,
            "finish": "stop",
            "score": score,
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }

    case.solve = lambda folder, kwargs: response(
        '{"final_answer":"3","bullet_ids":[]}', int(folder.name != "initial")
    )
    case.chat = lambda folder, kwargs: response('{"operations":[]}')
    case.run()
    assert case.scores == [0, 1, 1]
    methods = load(root / "repeat2/methods.py")
    for method in ("gepa", "reflexion"):
        limits = []

        def execute(bench, index, name, folder, instructions, phase):
            if phase != "first":
                assert "Check both operands." in instructions
            return result(methods.tasks[bench][index], 0)

        def ask(folder, prompt, limit, limits=limits, method=method):
            limits.append(limit)
            return {
                "answer": PROPOSAL if method == "gepa" else "Check both operands.",
                "finish": "stop",
            }

        methods.execute = execute
        methods.ask = ask
        methods.run("swe", 0, method)
        assert limits == ([4096] if method == "gepa" else [256, 256])


def offline(event, args):
    if event in {
        "socket.connect",
        "socket.sendto",
        "socket.getaddrinfo",
        "subprocess.Popen",
    }:
        raise RuntimeError(f"Unexpected external call: {event}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=SOURCES)
    parser.add_argument(
        "--install",
        action="store_true",
        help="Fetch pinned sources and cache the ACE tokenizer",
    )
    args = parser.parse_args()
    sources = args.sources.resolve()
    check_sources(sources, args.install)
    if args.install:
        import tiktoken

        tiktoken.get_encoding("cl100k_base")
    sys.addaudithook(offline)
    unavailable = SimpleNamespace(
        credential=None, quota=None, subscription_status=None, reviewed_retry=None
    )
    with (
        TemporaryDirectory() as temp,
        patch.dict(
            sys.modules,
            {
                "quota_policy": unavailable,
                "experiments.autosaddler_reproduction.go_gateway": unavailable,
            },
        ),
    ):
        root = Path(temp) / "launch"
        shutil.copytree(HERE / "launch", root)
        (root / "sources").symlink_to(sources, target_is_directory=True)
        (root / "original21").mkdir()
        (root / "original21/refsrc").symlink_to(
            sources / "reflexion/alfworld_runs", target_is_directory=True
        )
        (root / "h0.json").write_text('{"text":"Solve the task."}')
        os.environ["REFL_SRC"] = str(sources)
        sys.path.insert(0, str(root))
        with contextlib.redirect_stdout(io.StringIO()):
            first_series(root)
            second_series(root)
    print("ACE, GEPA, Reflexion: both controllers passed on synthetic data")


if __name__ == "__main__":
    main()

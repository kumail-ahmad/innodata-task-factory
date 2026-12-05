import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def run_suite(app_dir: Path, junit_path: Path, targets: list[str] | None = None) -> dict[str, str]:
    cmd = [sys.executable, "-m", "pytest", f"--junitxml={junit_path}", "-q"]
    if targets:
        cmd.extend(targets)
    subprocess.run(cmd, cwd=app_dir, capture_output=True, text=True)
    results: dict[str, str] = {}
    if not junit_path.exists():
        return results
    tree = ET.parse(junit_path)
    for tc in tree.iter("testcase"):
        classname = tc.attrib.get("classname", "")
        name = tc.attrib.get("name", "")
        failed = tc.find("failure") is not None or tc.find("error") is not None
        skipped = tc.find("skipped") is not None
        status = "skip" if skipped else ("fail" if failed else "pass")
        results[f"{classname}::{name}"] = status
        results[name] = status
    return results


def main() -> None:
    app_dir = Path(sys.argv[1])
    f2p_nodes: list[str] = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    p2p_nodes: list[str] = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
    reward_file = Path(sys.argv[4])

    # Run all tests in a single pytest invocation for speed and accuracy
    all_results = run_suite(app_dir, Path("/logs/verifier/junit.xml"))

    def passed(node_id: str, allow_missing: bool = False) -> bool:
        test_name = node_id.split("::")[-1]
        if test_name not in all_results:
            return allow_missing
        st = all_results[test_name]
        return st == "pass" or (allow_missing and st == "skip")

    p2p_ok = all(passed(n, allow_missing=True) for n in p2p_nodes) if p2p_nodes else True
    if not p2p_ok:
        reward = 0.0
    elif not f2p_nodes:
        reward = 0.0
    else:
        f2p_passed = sum(1 for n in f2p_nodes if passed(n))
        reward = 1.0 if f2p_passed == len(f2p_nodes) else round(f2p_passed / len(f2p_nodes), 4)

    reward_file.write_text(f"{reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

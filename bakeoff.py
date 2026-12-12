# ai-generated: 100% - Codex implemented the course's published SARIF matching and command line.
"""Compare SARIF findings with labelled defects (Lab 5, CI-SPEC P-14 through P-23)."""

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote


CLASS_CWES = {
    "secret": {259, 260, 321, 798},
    "injection": {74, 77, 78, 79, 80, 88, 89, 90, 91, 94, 95, 96, 611, 776, 917, 943, 1336},
    "deserialization": {502},
    "weak-crypto": {261, 326, 327, 328, 330, 331, 338, 759, 760, 916},
    "insecure-transport": {295, 297, 319, 322, 757},
    "path-traversal": {22, 23, 35, 36, 73},
    "ssrf": {918},
    "vulnerable-dependency": {937, 1035, 1104, 1395},
    "misconfiguration": {16, 215, 250, 489, 668, 732, 1188},
    "access-control": {284, 285, 639, 862, 863},
}
CWE_PATTERN = re.compile(r"(?<![a-z0-9])cwe-([0-9]+)", re.ASCII | re.IGNORECASE)
PACKAGE_TOKEN = re.compile(r"[a-zA-Z0-9._-]+")
TOOL_CLASSES = {
    "gitleaks": "secret",
    "grype": "vulnerable-dependency",
    "osv-scanner": "vulnerable-dependency",
}
TRIVY_TAGS = {
    "vulnerability": "vulnerable-dependency",
    "secret": "secret",
    "misconfiguration": "misconfiguration",
}
SEMGREP_NAMES = {"semgrep", "semgrep oss", "semgrep ce", "semgrep community edition", "semgrep pro"}


def obj(value):
    return value if isinstance(value, dict) else {}


def array(value):
    return value if isinstance(value, list) else []


def tool_id(driver):
    name = driver.get("name")
    if not isinstance(name, str):
        return "unknown"
    name = name.strip().lower()
    if name in SEMGREP_NAMES:
        return "semgrep"
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-") or "unknown"


def tags(entry):
    return [tag for tag in array(obj(entry.get("properties")).get("tags")) if isinstance(tag, str)]


def finding_classes(tool, result, rule):
    explicit = obj(result.get("properties")).get("class")
    if isinstance(explicit, str) and explicit in CLASS_CWES:
        return {explicit}
    if tool in TOOL_CLASSES:
        return {TOOL_CLASSES[tool]}
    rule_tags = tags(rule)
    if tool == "trivy":
        trivy_classes = {TRIVY_TAGS[tag.lower()] for tag in rule_tags if tag.lower() in TRIVY_TAGS}
        if trivy_classes:
            return trivy_classes
    cwes = {
        match.lstrip("0") for tag in tags(result) + rule_tags for match in CWE_PATTERN.findall(tag)
    }
    return {name for name, ids in CLASS_CWES.items() if any(str(number) in cwes for number in ids)}


def locate(result, root):
    locations = array(result.get("locations"))
    if not locations:
        return None
    physical = obj(obj(locations[0]).get("physicalLocation"))
    uri = obj(physical.get("artifactLocation")).get("uri")
    if not isinstance(uri, str) or not uri:
        return None
    path = unquote(uri)
    if path[:7].lower() == "file://":
        path = path[7:]
    parts = path.removeprefix("./").split("/")
    if root not in parts:
        return None
    file = "/".join(parts[len(parts) - 1 - parts[::-1].index(root):])
    region = obj(physical.get("region"))
    start, end = region.get("startLine"), region.get("endLine")
    if type(start) is not int or start < 1:
        return file, None, None
    return file, start, max(start, end) if type(end) is int else start


def normalize_package(name):
    return re.sub(r"[-_.]+", "-", name.lower())


def matching_ids(result, defects, classes, start, end):
    packages = set()
    if "vulnerable-dependency" in classes:
        message = obj(result.get("message")).get("text")
        if isinstance(message, str):
            packages = {normalize_package(token.strip("._-")) for token in PACKAGE_TOKEN.findall(message)}
    for defect in defects:
        weakness = defect["class"]
        if weakness not in classes:
            continue
        if weakness == "vulnerable-dependency":
            matches = normalize_package(defect["package"]) in packages
        else:
            matches = start is not None and start <= defect["end_line"] and defect["start_line"] <= end
        if matches:
            yield defect["id"]


def score(numerator, denominator):
    return round(numerator / denominator, 4) if denominator else None


def confusion_matrix(labels, sarif_documents):
    root = labels["set"]
    defect_count = len(labels["defects"])
    defects_by_file = defaultdict(list)
    for defect in labels["defects"]:
        defects_by_file[defect["file"]].append(defect)

    tools = {}
    for document in sarif_documents:
        for run in array(obj(document).get("runs")):
            if not isinstance(run, dict):
                continue
            driver = obj(obj(run.get("tool")).get("driver"))
            tool = tool_id(driver)
            found, false_positives = tools.setdefault(tool, (set(), set()))
            rules = {}
            for rule in array(driver.get("rules")):
                rule_key = obj(rule).get("id")
                if isinstance(rule_key, str):
                    rules.setdefault(rule_key, rule)
            for result in array(run.get("results")):
                if not isinstance(result, dict) or result.get("kind") not in (None, "fail") or result.get("suppressions"):
                    continue
                location = locate(result, root)
                if location is None:
                    continue
                file, start, end = location
                rule_id = result.get("ruleId")
                if not isinstance(rule_id, str):
                    rule_id = None
                classes = finding_classes(tool, result, rules.get(rule_id, {}))
                matched = set(matching_ids(result, defects_by_file.get(file, ()), classes, start, end))
                if matched:
                    found.update(matched)
                else:
                    false_positives.add((rule_id, file, start, end))

    metrics = {}
    for tool, (found, false_positives) in tools.items():
        tp, fp = len(found), len(false_positives)
        fn = defect_count - tp
        metrics[tool] = {
            "tp": tp, "fp": fp, "fn": fn,
            "precision": score(tp, tp + fp),
            "recall": score(tp, tp + fn),
            "f1": score(2 * tp, 2 * tp + fp + fn),
        }
    return {"set": root, "defects": defect_count, "tools": metrics}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("sarif", nargs="+", type=Path)
    args = parser.parse_args()
    labels = json.loads(args.labels.read_text(encoding="utf-8-sig"))
    documents = [json.loads(path.read_text(encoding="utf-8-sig")) for path in args.sarif]
    json.dump(confusion_matrix(labels, documents), sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()

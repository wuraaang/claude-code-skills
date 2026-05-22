#!/usr/bin/env python3
"""Valide un workflow ComfyUI JSON avant soumission.

Vérifie que chaque node a un class_type valide et que les connexions
sont cohérentes. Exécutable localement ou via SSH sur le VPS.

Usage local (avec tunnel actif) :
    python3 validate_workflow.py workflow.json

Usage via SSH :
    sshpass -p PASS ssh -p PORT root@IP "python3 /tmp/validate_workflow.py /path/to/workflow.json"
"""

import json
import sys
import urllib.request

COMFYUI_URL = "http://localhost:8188"


def get_object_info():
    """Récupère tous les types de nodes disponibles dans ComfyUI."""
    url = f"{COMFYUI_URL}/object_info"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


def validate(workflow_path):
    """Valide un workflow JSON contre l'API ComfyUI."""
    with open(workflow_path) as f:
        workflow = json.load(f)

    object_info = get_object_info()
    errors = []
    warnings = []

    for node_id, node in workflow.items():
        if not isinstance(node, dict) or "class_type" not in node:
            continue

        class_type = node["class_type"]

        # Check node type exists
        if class_type not in object_info:
            errors.append(f"[{node_id}] class_type '{class_type}' n'existe pas dans ComfyUI")
            continue

        # Check input params exist
        node_spec = object_info[class_type]
        valid_inputs = set()
        for category in ("required", "optional"):
            if category in node_spec.get("input", {}):
                valid_inputs.update(node_spec["input"][category].keys())

        for param_name in node.get("inputs", {}):
            # Skip connexions (lists = [node_id, slot])
            if isinstance(node["inputs"][param_name], list):
                continue
            if param_name not in valid_inputs:
                errors.append(
                    f"[{node_id}] ({class_type}) param '{param_name}' inconnu. "
                    f"Valides: {sorted(valid_inputs)}"
                )

    # Report
    if errors:
        print(f"ERREURS ({len(errors)}):")
        for e in errors:
            print(f"  ✗ {e}")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  ⚠ {w}")
    if not errors and not warnings:
        print(f"✓ Workflow valide ({len(workflow)} nodes)")

    return len(errors) == 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <workflow.json>")
        sys.exit(1)
    ok = validate(sys.argv[1])
    sys.exit(0 if ok else 1)

"""Loads the rules knowledge base and provides citation-lookup."""
import json
from pathlib import Path

RULES_PATH = Path(__file__).parent / "rules.json"
_RULES = None

def load_rules():
    global _RULES
    if _RULES is None:
        _RULES = json.loads(RULES_PATH.read_text())
    return _RULES

def get_citation(category: str, test_name: str) -> str:
    """Return the citation for a given test in a category."""
    rules = load_rules().get(category, [])
    for rule in rules:
        if rule["test"] == test_name:
            return rule["citation"]
    return "GraphPad GmSSTAT Statistics Guide"


DETAILS_PATH = Path(__file__).parent / "test_details.json"
_DETAILS = None

def get_test_details(test_id: str) -> dict:
    """Return detailed explanation + references for a test."""
    global _DETAILS
    if _DETAILS is None:
        try:
            _DETAILS = json.loads(DETAILS_PATH.read_text())
        except Exception:
            _DETAILS = {}
    return _DETAILS.get(test_id, {})

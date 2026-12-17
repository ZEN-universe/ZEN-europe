"""Unit tests for the dataset structure page of the docs, docs/source_tree_docs.py."""

import json
import re
import sys
from pathlib import Path

import pytest
from zen_creator import source_tree

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "docs"))
from source_tree_docs import PACKAGE, REPOSITORY, render_page  # noqa: E402


@pytest.fixture(scope="module")
def tree() -> dict:
    return source_tree(PACKAGE, REPOSITORY)


def uses_of(tree: dict, element: str, attribute: str) -> dict[str, dict]:
    uses = tree["elements"][element]["attributes"][attribute]["uses"]
    return {use["id"].rsplit(".", 1)[1]: use for use in uses}


def test_every_id_is_described(tree):
    nodes = tree["nodes"]
    for element in tree["elements"].values():
        for attribute in element["attributes"].values():
            assert all(use["id"] in nodes for use in attribute["uses"])
    for node in nodes.values():
        assert all(use["id"] in nodes for use in node.get("uses", []))
        assert all(target in nodes for target in node.get("inputs", {}).values())


def test_every_collection_has_inputs_and_every_dataset_metadata(tree):
    for target, node in tree["nodes"].items():
        if node["kind"] == "collection":
            assert node["inputs"], target
        if node["kind"] == "dataset":
            assert node["metadata"] is not None, target


def test_attribute_reaches_its_collection(tree):
    uses = uses_of(tree, "electricity", "demand")
    assert uses["ElectricityDemand"]["methods"] == ["get_demand"]


def test_conditions_of_a_use_are_listed(tree):
    existing = uses_of(tree, "ammonia_ICE_ship", "capacity_existing")
    assert existing["AlternativeFuelShips"]["conditions"] == [
        "self.settings.investment.use_existing_capacities"
    ]


def test_dataset_raw_path_is_linked_to_the_repository(tree):
    bfe = next(n for n in tree["nodes"].values() if n["class"] == "BFE")
    raw = bfe["raw"][0]
    assert raw["path"] == "02-carrier/heat/12361-VWZ_Webtabellen_2024.xlsx"
    assert raw["url"].startswith(f"{REPOSITORY}/tree/main/data/raw_data/")


def test_page_embeds_the_data_for_the_script():
    data = {"elements": {}, "nodes": {"a": {"doc": "ends the </script> tag"}}}
    page = render_page(data)
    assert "Dataset structure" in page
    assert 'id="source-tree-app"' in page
    embedded = re.search(r'id="source-tree-data">(.*)</script>', page).group(1)
    assert "</script" not in embedded
    assert json.loads(embedded.replace("<\\/", "</")) == data

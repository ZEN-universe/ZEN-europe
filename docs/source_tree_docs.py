"""Write the dataset structure page of the documentation.

The connections between the elements, attributes, dataset collections and datasets
are read from the code by ``zen_creator.source_tree`` at every documentation build.
``_static/source_tree.js`` draws them as an interactive diagram.
"""

import json
import os
from pathlib import Path
from typing import Any

from zen_creator import source_tree

PACKAGE = "zen_europe"
REPOSITORY = "https://github.com/ZEN-universe/ZEN-europe"


def render_page(tree: dict[str, Any]) -> str:
    data = json.dumps(tree, separators=(",", ":")).replace("</", "<\\/")
    return "\n".join(
        [
            ".. _source_tree:",
            "",
            "#################",
            "Dataset structure",
            "#################",
            "",
            "Follow the value of an attribute to the dataset collections, datasets "
            "and raw data it is calculated from. On each node, ‹ shows what uses "
            "it and › what it uses. Click again to hide them, and use × to remove "
            "the node.",
            "",
            ".. raw:: html",
            "",
            # not "source-tree": Sphinx gives that id to the section of the title
            '   <div id="source-tree-app" class="source-graph"></div>',
            f'   <script type="application/json" id="source-tree-data">{data}</script>',
            "",
        ]
    )


def write_source_tree_docs(app) -> None:
    """Write the page to files/generated/source_tree.rst in the docs folder."""
    commit = os.environ.get("READTHEDOCS_GIT_COMMIT_HASH", "main")
    tree = source_tree(PACKAGE, REPOSITORY, commit)
    out = Path(app.confdir) / "files" / "generated" / "source_tree.rst"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_page(tree), encoding="utf-8")

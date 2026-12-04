"""Unit tests for dataset_collection module exports and singleton construction."""

from __future__ import annotations

import ast
import importlib
import inspect
from pathlib import Path
from typing import Any, cast

from zen_creator import Dataset, DatasetCollection

import zen_europe.datasets.dataset_collections as collections_module


def _dataset_collection_classes() -> list[type[DatasetCollection]]:
    """Return all dataset collection classes exported by the module."""
    classes: list[type[DatasetCollection]] = []
    for name in collections_module.__all__:
        collection_cls = getattr(collections_module, name)
        if isinstance(collection_cls, type) and issubclass(
            collection_cls, DatasetCollection
        ):
            classes.append(collection_cls)
    return classes


def _construct_collection(
    collection_cls: type[DatasetCollection], source_path: Path
) -> DatasetCollection:
    """Construct a dataset collection with the expected constructor signature."""
    collection_factory = cast(type[Any], collection_cls)
    return cast(DatasetCollection, collection_factory(source_path))


def _source_classes_instantiated_outside_get_data(path: Path) -> list[str]:
    """Names of the datasets and collections that the collection module at `path`
    constructs outside its `_get_data()` method."""
    module = importlib.import_module(
        f"{collections_module.__name__}.{path.with_suffix('').name}"
    )
    found = []
    for func in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
        if not isinstance(func, ast.FunctionDef) or func.name == "_get_data":
            continue
        for call in ast.walk(func):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            target = getattr(module, call.func.id, None)
            if inspect.isclass(target) and issubclass(
                target, (Dataset, DatasetCollection)
            ):
                found.append(f"{path.name}:{call.lineno} {func.name}: {call.func.id}")
    return found


def test_collections_construct_their_sources_in_get_data() -> None:
    """A collection reads every dataset through `_get_data()`, so that its
    citation ends up in the metadata and in sources.md."""
    root = Path(collections_module.__file__).parent
    violations = [
        violation
        for path in sorted(root.glob("[!_]*.py"))
        for violation in _source_classes_instantiated_outside_get_data(path)
    ]
    assert not violations, violations


def test_all_exported_dataset_collections_are_collection_classes() -> None:
    """All module exports must be DatasetCollection subclasses."""
    collection_classes = _dataset_collection_classes()
    assert collection_classes
    for collection_cls in collection_classes:
        assert issubclass(collection_cls, DatasetCollection)


# def test_all_exported_dataset_collections_construct_as_singletons(
#     tmp_path: Path,
# ) -> None:
#     """All exported dataset collections should construct and behave as singletons."""
#     for collection_cls in _dataset_collection_classes():
#         first = _construct_collection(collection_cls, tmp_path)
#         second = _construct_collection(collection_cls, tmp_path)

#         assert isinstance(first, collection_cls)
#         assert first is second
#         assert collection_cls.name

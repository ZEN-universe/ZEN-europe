# AGENTS.md

Rules for coding agents working on ZEN-europe. ZEN-europe builds ZEN-garden input
datasets for Europe on top of ZEN-creator, which holds the base classes (`Element`,
`Attribute`, `Dataset`, `DatasetCollection`, `MetaData`, `SourceInformation`,
`AssumptionInformation`, ...). The developer guide,
[docs/files/developer_guide/extending.rst](docs/files/developer_guide/extending.rst),
explains how to add elements, datasets, collections, settings and scenarios; read it
before extending the model. This file lists the rules that apply on top of it.

## Before you start

- If an instruction looks like it has a slip or leaves something out (a value that
  breaks a convention, a missing component), ask before implementing it. Do not
  implement it as written and flag it afterwards, and do not silently fix it.
- Before writing a helper, search ZEN-europe (`zen_europe/utils/`, the datasets and
  collections) and ZEN-creator for an existing function or class that does the job.
  Do not duplicate existing functions. Changes to ZEN-creator base classes belong in
  the ZEN-creator repository; ask before making them.

## Elements

- One element class per file, in the folder of its type (`elements/carriers/`,
  `elements/conversion_technologies/`, ...).
- Each element inherits directly from its ZEN-creator class (`Carrier`,
  `ConversionTechnology`, `RetrofittingTechnology`, `StorageTechnology`,
  `TransportTechnology`). Do not create group classes or mixins between them, such as a
  `CombinedHeatAndPowerPlant` parent of `biomass_CHP` and `natural_gas_CHP`. Logic that
  several elements share goes in a dataset collection (data) or a function in
  `zen_europe/utils/` (code).
- Elements only map attributes to a dataset, a collection or an assumption. They do not
  read or transform data.
- A new technology follows the same logic as its siblings and implements the global
  settings they implement. For conversion technologies this means at least
  `investment.use_existing_capacities`, `investment.use_diffusion_rates` and
  `investment.use_construction_times`; check the closest existing technology for others.
- Register a new element in the `__init__.py` of its folder and in every sector it
  belongs to. Every carrier it uses must be part of the model.

## Values and their sources

- A value taken from a source goes in that source's `Dataset`. Create the dataset if it
  does not exist. Element classes contain no values from a source.
- Use the exact value from the source data, computed from the raw data where possible.
  Where a source gives a range, use its mean. When a sourced value changes, report the
  change (old → new) to the user.
- Every final value written to the dataset without a source carries an
  `AssumptionInformation` that states the assumption. Intermediate model choices without
  a source (for example a cutoff or a margin) may be module or class constants of a
  collection, explained in the description of its `SourceInformation`.
- Common constants, especially physical constants and unit conversions, go in
  `zen_europe/utils/constants.py` (`Constants`), with a docstring and a reference where
  the value is not definitional. Do not redefine them locally.
- Leave out values that equal the ZEN-creator default.
- Conventions: NUTS0 country codes, ZEN-europe technology and carrier names, costs in
  `settings.time.price_year`, time series from `settings.time.time_series_year`.

## Datasets and dataset collections

- One dataset class per file, named after its source.
- Every dataset has complete `MetaData` with a URL or DOI that resolves.
  `tests/unit/test_datasets.py` checks that one is set and `tests/network/test_urls.py`
  checks that it resolves.
- A dataset does not import another dataset class. The only exception is the ECB
  currency and inflation conversion (`ECBInflation`, `ECBDollar2Euro`). Module-level
  constants and shared schemas (such as `financial/_cost_schema.py`) may be imported.
  When an attribute needs data from more than one source, combine them in a
  `DatasetCollection`.
- A collection returns every dataset or collection it uses from `_get_data()` and only
  reads them through `self.data`, so that their citations reach `sources.md`. It does
  not instantiate datasets anywhere else.
- Datasets are singletons: the arguments of the first call are the ones that are used.
- Raw files go in the matching folder of `data/raw_data/`. Downloaded data is cached:
  add an `overwrite_<dataset>` flag to `CacheSettings` and a pattern to
  `CACHE_PROVIDERS` in `zen_europe/settings/cache.py`, and the same pattern to the cache
  section of `.gitignore`. Caches are never committed.

## Settings and scenarios

- Every choice that changes the generated dataset is a setting. A new setting's default
  reproduces the previous dataset.
- A scenario that varies one attribute is defined in that attribute's `_set_<attribute>()`
  method and switched on by a flag in `ScenarioSettings`.

## Code style

- Keep modules short and readable from top to bottom: one entry point whose body reads
  as the steps of the method, few helpers, no duplicated lists or descriptions.
- If existing classes, functions, datasets or settings become unused, outdated or
  redundant, list them for the user and ask whether they can be removed. Do not delete
  them unasked, in particular not while the code that replaces them is still in
  development.

## Checks before handing over

1. `black .`, `ruff check .` and `mypy .` pass (CI checks the whole repository).
2. `pytest tests/unit` and `pytest tests/end_to_end` pass. Run `pytest tests/network`
   when datasets or URLs changed. Do not change a test to make it pass without asking.
3. New datasets, collections, elements, sectors and settings are covered by a test in
   the matching `tests/unit/test_*.py`. A bug fix comes with a test that fails without
   the fix.
4. The default dataset builds (`zen-europe`); every variant builds
   (`zen-europe --all`) if variants are affected.
5. Docstrings, `docs/` (new elements, settings, sectors) and the developer guide are up
   to date with the change.

## Git and pull requests

- Never use `git stash`. The working tree often holds uncommitted and staged work of
  the user that a stash round trip can lose. Get a baseline with `git worktree add`
  instead.
- One topic per pull request. Fill in `.github/pull_request_template.md`: the list of
  changes uses the types `data`, `fix`, `feat`, `docs`, `chore` and `breaking`, which
  set the version bump, and "Effect on the generated dataset" names the elements and
  attributes whose values change.

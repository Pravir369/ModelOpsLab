import itertools
import logging
import random

logger = logging.getLogger(__name__)

DEFAULT_SEARCH_SPACE = {
    "n_estimators": [100, 200, 300],
    "max_depth": [4, 6, 8],
    "learning_rate": [0.01, 0.05, 0.1],
}

MAX_GRID_COMBINATIONS = 20


def _generate_grid_combinations(search_space: dict) -> list[dict]:
    keys = list(search_space.keys())
    values = [search_space[k] for k in keys]
    combos = [dict(zip(keys, combo)) for combo in itertools.product(*values)]
    if len(combos) > MAX_GRID_COMBINATIONS:
        logger.warning(
            "Grid has %d combinations; capping at %d",
            len(combos),
            MAX_GRID_COMBINATIONS,
        )
        combos = combos[:MAX_GRID_COMBINATIONS]
    return combos


def _generate_random_combinations(
    search_space: dict, n_iterations: int
) -> list[dict]:
    combos: list[dict] = []
    keys = list(search_space.keys())
    seen: set[tuple] = set()
    max_possible = 1
    for v in search_space.values():
        max_possible *= len(v)

    n_iterations = min(n_iterations, max_possible)

    while len(combos) < n_iterations:
        sample = tuple(random.choice(v) for v in [search_space[k] for k in keys])
        if sample in seen:
            continue
        seen.add(sample)
        combos.append(dict(zip(keys, sample)))

    return combos


def run_hyperparameter_search(
    dataset_version,
    search_type: str,
    search_space: dict | None = None,
    search_iterations: int = 5,
    base_hyperparameters: dict | None = None,
) -> list[dict]:
    from app.ml.trainer import run_training

    space = search_space or DEFAULT_SEARCH_SPACE

    if search_type == "grid":
        combinations = _generate_grid_combinations(space)
    elif search_type == "random":
        combinations = _generate_random_combinations(space, search_iterations)
    else:
        raise ValueError(f"Unknown search_type: {search_type!r}. Use 'grid' or 'random'.")

    logger.info(
        "Running %s search: %d combinations over %s",
        search_type,
        len(combinations),
        list(space.keys()),
    )

    results: list[dict] = []
    for i, combo in enumerate(combinations, 1):
        hp = {**(base_hyperparameters or {}), **combo}
        logger.info("  [%d/%d] Training with %s", i, len(combinations), combo)
        result = run_training(
            dataset_version=dataset_version,
            hyperparameters=hp,
        )
        result["hyperparameters"] = hp
        results.append(result)

    results.sort(key=lambda r: r["metrics"].get("roc_auc", 0), reverse=True)
    return results

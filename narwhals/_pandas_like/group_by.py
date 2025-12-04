from __future__ import annotations

import collections
import warnings
from copy import copy
from typing import TYPE_CHECKING
from typing import Any
from typing import Callable
from typing import Iterable
from typing import Iterator

from narwhals._pandas_like.utils import is_simple_aggregation
from narwhals._pandas_like.utils import item
from narwhals._pandas_like.utils import parse_into_exprs
from narwhals._pandas_like.utils import series_from_iterable
from narwhals.dependencies import get_pandas
from narwhals.utils import parse_version
from narwhals.utils import remove_prefix

if TYPE_CHECKING:
    from narwhals._pandas_like.dataframe import PandasDataFrame
    from narwhals._pandas_like.expr import PandasExpr
    from narwhals._pandas_like.typing import IntoPandasExpr

POLARS_TO_PANDAS_AGGREGATIONS = {
    "len": "size",
}


class PandasGroupBy:

    def __init__(self, df: PandasDataFrame, keys: list[str]) -> None:
        self._df = df
        self._keys = keys
        self._grouped = df._dataframe.groupby(keys)

    def agg(self, *aggs: (IntoPandasExpr | Iterable[IntoPandasExpr]), **
        named_aggs: IntoPandasExpr) -> PandasDataFrame:
        pd = get_pandas()
        exprs = parse_into_exprs(*aggs, **named_aggs)
        output_names = []
        for expr in exprs:
            if expr._output_names is None:
                raise ValueError("Output names must be specified for aggregation")
            output_names.extend(expr._output_names)
        return agg_pandas(
            self._grouped,
            exprs,
            self._keys,
            output_names,
            self._from_dataframe,
            "pandas",
        )

    def _from_dataframe(self, df: PandasDataFrame) -> PandasDataFrame:
        return self._df._from_dataframe(df)

    def __iter__(self) -> Iterator[tuple[Any, PandasDataFrame]]:
        for group_key, group_df in self._grouped:
            if isinstance(group_key, tuple):
                group_key = list(group_key)
            else:
                group_key = [group_key]
            yield (group_key[0] if len(group_key) == 1 else tuple(group_key),
                   self._from_dataframe(group_df))


def agg_pandas(  # noqa: PLR0913
    grouped: Any,
    exprs: list[PandasExpr],
    keys: list[str],
    output_names: list[str],
    from_dataframe: Callable[[Any], PandasDataFrame],
    implementation: Any,
) -> PandasDataFrame:
    """
    This should be the fastpath, but cuDF is too far behind to use it.

    - https://github.com/rapidsai/cudf/issues/15118
    - https://github.com/rapidsai/cudf/issues/15084
    """
    pd = get_pandas()

    all_simple_aggs = True
    for expr in exprs:
        if not is_simple_aggregation(expr):
            all_simple_aggs = False
            break

    if all_simple_aggs:
        simple_aggregations: dict[str, tuple[str, str]] = {}
        for expr in exprs:
            if expr._depth == 0:
                # e.g. agg(nw.len())
                assert expr._output_names is not None
                function_name = POLARS_TO_PANDAS_AGGREGATIONS.get(
                    expr._function_name, expr._function_name
                )
                for output_name in expr._output_names:
                    simple_aggregations[output_name] = (keys[0], function_name)
                continue

            # e.g. agg(nw.mean('a'))
            assert expr._depth == 1
            assert expr._root_names is not None
            assert expr._output_names is not None
            for root_name, output_name in zip(expr._root_names, expr._output_names):
                name = remove_prefix(expr._function_name, "col->")
                simple_aggregations[output_name] = (root_name, name)

        aggs = collections.defaultdict(list)
        name_mapping = {}
        for output_name, named_agg in simple_aggregations.items():
            aggs[named_agg[0]].append(named_agg[1])
            name_mapping[f"{named_agg[0]}_{named_agg[1]}"] = output_name
        try:
            result_simple = grouped.agg(aggs)
        except AttributeError as exc:
            raise RuntimeError(
                "Failed to aggregated - does your aggregation function return a scalar?"
            ) from exc
        result_simple.columns = [f"{a}_{b}" for a, b in result_simple.columns]
        result_simple = result_simple.rename(columns=name_mapping).reset_index()
        return from_dataframe(result_simple.loc[:, output_names])

    warnings.warn(
        "Found complex group-by expression, which can't be expressed efficiently with the "
        "pandas API. If you can, please rewrite your query such that group-by aggregations "
        "are simple (e.g. mean, std, min, max, ...).",
        UserWarning,
        stacklevel=2,
    )

    def func(df: Any) -> Any:
        out_group = []
        out_names = []
        for expr in exprs:
            results_keys = expr._call(from_dataframe(df))
            for result_keys in results_keys:
                out_group.append(item(result_keys._series))
                out_names.append(result_keys.name)
        return series_from_iterable(
            out_group, index=out_names, name="", implementation=implementation
        )

    if implementation == "pandas":
        pd = get_pandas()

        if parse_version(pd.__version__) < parse_version("2.2.0"):  # pragma: no cover
            result_complex = grouped.apply(func)
        else:
            result_complex = grouped.apply(func, include_groups=False)
    else:  # pragma: no cover
        result_complex = grouped.apply(func)

    result = result_complex.reset_index()
    return from_dataframe(result.loc[:, output_names])

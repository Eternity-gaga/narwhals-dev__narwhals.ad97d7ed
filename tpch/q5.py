# ruff: noqa
from datetime import datetime
from typing import Any
import pandas as pd

import polars

import narwhals as nw


def q5(region_ds_raw: Any, nation_ds_raw: Any, customer_ds_raw: Any,
    lineitem_ds_raw: Any, orders_ds_raw: Any, supplier_ds_raw: Any) ->Any:
    """TODO: Implement this function"""
    region = nw.from_native(region_ds_raw)
    nation = nw.from_native(nation_ds_raw)
    customer = nw.from_native(customer_ds_raw)
    lineitem = nw.from_native(lineitem_ds_raw)
    orders = nw.from_native(orders_ds_raw)
    supplier = nw.from_native(supplier_ds_raw)
    
    date1 = datetime.strptime("1994-01-01", "%Y-%m-%d")
    date2 = datetime.strptime("1995-01-01", "%Y-%m-%d")
    
    result = (
        region.join(nation, left_on="r_regionkey", right_on="n_regionkey")
        .join(customer, left_on="n_nationkey", right_on="c_nationkey")
        .join(orders, left_on="c_custkey", right_on="o_custkey")
        .join(lineitem, left_on="o_orderkey", right_on="l_orderkey")
        .join(supplier, left_on="l_suppkey", right_on="s_suppkey")
        .join(nation, left_on="s_nationkey", right_on="n_nationkey")
        .filter(nw.col("r_name") == "ASIA")
        .filter(nw.col("o_orderdate") >= date1)
        .filter(nw.col("o_orderdate") < date2)
        .group_by("n_name")
        .agg((nw.col("l_extendedprice") * (1 - nw.col("l_discount"))).sum().alias("revenue"))
        .sort("revenue", descending=True)
        .select(["n_name", "revenue"])
    )
    
    return nw.to_native(result)


region_ds = pd.read_parquet(
    "../tpch-data/s1/region.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
nation_ds = pd.read_parquet(
    "../tpch-data/s1/nation.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
customer_ds = pd.read_parquet(
    "../tpch-data/s1/customer.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
lineitem_ds = pd.read_parquet(
    "../tpch-data/s1/lineitem.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
orders_ds = pd.read_parquet(
    "../tpch-data/s1/orders.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
supplier_ds = pd.read_parquet(
    "../tpch-data/s1/supplier.parquet", engine="pyarrow", dtype_backend="pyarrow"
)
print(
    q5(
        region_ds,
        nation_ds,
        customer_ds,
        lineitem_ds,
        orders_ds,
        supplier_ds,
    )
)
region_ds = polars.scan_parquet("../tpch-data/region.parquet")
nation_ds = polars.scan_parquet("../tpch-data/nation.parquet")
customer_ds = polars.scan_parquet("../tpch-data/customer.parquet")
lineitem_ds = polars.scan_parquet("../tpch-data/lineitem.parquet")
orders_ds = polars.scan_parquet("../tpch-data/orders.parquet")
supplier_ds = polars.scan_parquet("../tpch-data/supplier.parquet")
print(
    q5(
        region_ds,
        nation_ds,
        customer_ds,
        lineitem_ds,
        orders_ds,
        supplier_ds,
    )
)

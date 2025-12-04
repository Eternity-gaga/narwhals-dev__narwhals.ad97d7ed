# ruff: noqa
from typing import Any

from datetime import datetime

import polars
import pandas as pd

import narwhals as nw
import polars

polars.Config.set_tbl_cols(10)
pd.set_option("display.max_columns", 10)


def q3(customer_ds_raw: Any, line_item_ds_raw: Any, orders_ds_raw: Any) -> Any:
    """TODO: Implement this function"""
    # Convert inputs to narwhals DataFrames for unified processing
    customer_df = nw.from_native(customer_ds_raw)
    lineitem_df = nw.from_native(line_item_ds_raw)
    orders_df = nw.from_native(orders_ds_raw)
    
    # Define date filter (1995-03-01 to 1995-03-31 as per TPC-H)
    date_filter = (orders_df['o_orderdate'] >= nw.to_datetime('1995-03-01')) & \
                  (orders_df['o_orderdate'] < nw.to_datetime('1995-04-01'))
    
    # Join and filter data
    result = (
        customer_df
        .join(orders_df, left_on='c_custkey', right_on='o_custkey')
        .join(lineitem_df, left_on='o_orderkey', right_on='l_orderkey')
        .filter(date_filter)
        .with_columns(
            revenue=(lineitem_df['l_extendedprice'] * (1 - lineitem_df['l_discount']))
        )
        .group_by(['c_custkey', 'c_name', 'c_acctbal', 'c_phone', 'c_address', 'c_comment', 'c_nationkey'])
        .agg(nw.sum('revenue').alias('revenue'))
        .sort('revenue', descending=True)
        .head(10)
    )
    
    return result.to_native()


customer_ds = polars.scan_parquet("../tpch-data/s1/customer.parquet")
lineitem_ds = polars.scan_parquet("../tpch-data/s1/lineitem.parquet")
orders_ds = polars.scan_parquet("../tpch-data/s1/orders.parquet")
print(
    q3(
        customer_ds.collect().to_pandas(),
        lineitem_ds.collect().to_pandas(),
        orders_ds.collect().to_pandas(),
    )
)
print(
    q3(
        customer_ds,
        lineitem_ds,
        orders_ds,
    ).collect()
)

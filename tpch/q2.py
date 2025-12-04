# ruff: noqa
from typing import Any

import polars
import pandas as pd

import narwhals as nw

polars.Config.set_tbl_cols(10)
pd.set_option("display.max_columns", 10)


def q2(region_ds_raw: Any, nation_ds_raw: Any, supplier_ds_raw: Any,
    part_ds_raw: Any, part_supp_ds_raw: Any) -> Any:
    """Find the minimum cost supplier for parts that meet certain criteria"""
    # Convert inputs to Narwhals DataFrames
    region = nw.from_native(region_ds_raw)
    nation = nw.from_native(nation_ds_raw)
    supplier = nw.from_native(supplier_ds_raw)
    part = nw.from_native(part_ds_raw)
    partsupp = nw.from_native(part_supp_ds_raw)
    
    # Filter for EUROPE region
    europe = region.filter(nw.col("r_name") == "EUROPE")
    
    # Join nation with region
    europe_nations = nation.join(europe, left_on="n_regionkey", right_on="r_regionkey")
    
    # Join supplier with european nations
    europe_suppliers = supplier.join(
        europe_nations, left_on="s_nationkey", right_on="n_nationkey"
    )
    
    # Filter parts by size and type
    filtered_parts = part.filter(
        (nw.col("p_size") == 15) & 
        (nw.col("p_type").str.ends_with("BRASS"))
    )
    
    # Join parts with partsupp
    part_suppliers = filtered_parts.join(
        partsupp, left_on="p_partkey", right_on="ps_partkey"
    )
    
    # Join with european suppliers
    europe_part_suppliers = part_suppliers.join(
        europe_suppliers, left_on="ps_suppkey", right_on="s_suppkey"
    )
    
    # Calculate supply cost
    supply_cost = europe_part_suppliers.with_columns(
        (nw.col("ps_supplycost") * nw.col("ps_availqty")).alias("value")
    )
    
    # Find min cost per part
    min_cost = supply_cost.group_by("p_partkey").agg(
        nw.min("value").alias("min_value")
    )
    
    # Join back to get full details
    result = supply_cost.join(
        min_cost,
        (nw.col("p_partkey") == nw.col("p_partkey_right")) & 
        (nw.col("value") == nw.col("min_value")),
        how="inner"
    )
    
    # Select required columns and sort
    final_result = result.select([
        "s_acctbal", "s_name", "n_name", "p_partkey", 
        "p_mfgr", "s_address", "s_phone", "s_comment"
    ]).sort(
        by=["s_acctbal", "n_name", "s_name", "p_partkey"],
        descending=[True, False, False, False]
    )
    
    return final_result


region_ds = polars.scan_parquet("../tpch-data/s1/region.parquet")
ration_ds = polars.scan_parquet("../tpch-data/s1/nation.parquet")
supplier_ds = polars.scan_parquet("../tpch-data/s1/supplier.parquet")
part_ds = polars.scan_parquet("../tpch-data/s1/part.parquet")
part_supp_ds = polars.scan_parquet("../tpch-data/s1/partsupp.parquet")
print(
    q2(
        region_ds.collect().to_pandas(),
        ration_ds.collect().to_pandas(),
        supplier_ds.collect().to_pandas(),
        part_ds.collect().to_pandas(),
        part_supp_ds.collect().to_pandas(),
    )
)
print(
    q2(
        region_ds,
        ration_ds,
        supplier_ds,
        part_ds,
        part_supp_ds,
    ).collect()
)

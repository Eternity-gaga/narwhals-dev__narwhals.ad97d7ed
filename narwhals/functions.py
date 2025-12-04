from __future__ import annotations

from typing import TYPE_CHECKING
from typing import Iterable
from typing import Literal

from narwhals.utils import validate_laziness
from narwhals.utils import validate_same_library

if TYPE_CHECKING:
    from narwhals.dataframe import DataFrame
    from narwhals.dataframe import LazyFrame


def concat(items: Iterable[DataFrame | LazyFrame], *, how: Literal[
    'horizontal', 'vertical']='vertical') ->(DataFrame | LazyFrame):
    """TODO: Implement this function"""
    if not items:
        raise ValueError("No items to concatenate")
    
    # Validate all items are from same library
    validate_same_library(items)
    
    # Check if we're dealing with lazy frames
    is_lazy = all(item._is_lazy for item in items)
    validate_laziness(items)
    
    # Get the first item's library
    library = next(iter(items))._library
    
    # Convert to native dataframes
    native_items = [item._dataframe for item in items]
    
    # Perform concatenation
    if how == 'vertical':
        result = library.concat(native_items, axis=0)
    elif how == 'horizontal':
        result = library.concat(native_items, axis=1)
    else:
        raise ValueError(f"Invalid how parameter: {how}")
    
    # Return appropriate wrapper type
    if is_lazy:
        from narwhals.dataframe import LazyFrame
        return LazyFrame(result, library=library)
    else:
        from narwhals.dataframe import DataFrame
        return DataFrame(result, library=library)

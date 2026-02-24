from typing import Optional


class QueryFilters:
    def __init__(
        self,
        rating_min: Optional[float] = None,
        rating_max: Optional[float] = None,
        timestamp_start: Optional[str] = None,
        timestamp_end: Optional[str] = None,
    ) -> None:
        self.rating_min = rating_min
        self.rating_max = rating_max
        self.timestamp_start = timestamp_start
        self.timestamp_end = timestamp_end

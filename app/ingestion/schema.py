from dataclasses import dataclass
import pandas as pd


@dataclass
class ColumnMap:
    id_col: str | None
    title_col: str | None
    text_col: str
    rating_col: str | None
    timestamp_col: str | None


def detect_columns(df: pd.DataFrame) -> ColumnMap:
    columns = {col.lower().strip(): col for col in df.columns}
    text_col = columns.get("text")
    if not text_col:
        raise ValueError("CSV must include a 'text' column")
    return ColumnMap(
        id_col=columns.get("id"),
        title_col=columns.get("title"),
        text_col=text_col,
        rating_col=columns.get("rating"),
        timestamp_col=columns.get("timestamp"),
    )

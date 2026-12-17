"""Naive reference model: median price per group."""
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin


class GroupMedianRegressor(BaseEstimator, RegressorMixin):
    """Predict the median training price of the row's group (e.g. city x room type)."""

    def __init__(self, group_cols=("city", "room_type")):
        self.group_cols = group_cols

    def fit(self, X: pd.DataFrame, y):
        cols = list(self.group_cols)
        frame = X[cols].assign(_y=pd.Series(y, index=X.index))
        self.medians_ = frame.groupby(cols)["_y"].median()
        self.global_median_ = float(pd.Series(y).median())
        return self

    def predict(self, X: pd.DataFrame):
        keys = pd.MultiIndex.from_frame(X[list(self.group_cols)])
        preds = self.medians_.reindex(keys).to_numpy()
        return pd.Series(preds).fillna(self.global_median_).to_numpy()

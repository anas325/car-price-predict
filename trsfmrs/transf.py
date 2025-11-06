from sklearn.base import BaseEstimator, TransformerMixin
import numpy as np





class FeatureAdder(BaseEstimator, TransformerMixin):
    def __init__(self, avgs):
        self.avgs = avgs
        

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df = X.copy()
        df = df.merge(self.avgs, on=['brand','model'], how='left')


        y = df['kilometrage']/(2025-df['year'])
        z = (df['avg_price'])*(y / df['kilometrage'])
        df['score'] = np.log1p(z)
        return X

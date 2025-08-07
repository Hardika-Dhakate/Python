from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.pipeline import make_pipeline
from sklearn.neighbors import KNeighborsClassifier
import pandas as pd
import numpy as np

class NumericForecaster:
    def __init__(self, model_type='linear'):
        self.model_type = model_type
        if model_type == 'linear':
            self.model = LinearRegression()
        elif model_type == 'polynomial':
            self.model = make_pipeline(
                PolynomialFeatures(degree=2),
                LinearRegression()
            )
        elif model_type == 'multiple':
            self.model = LinearRegression()
    
    def train(self, X, y):
        """Train the numeric forecasting model"""
        # Ensure X is 2D for multiple regression
        if hasattr(X, 'values'):
            X = X.values
        
        if len(X.shape) == 1:
            X = X.reshape(-1, 1)
        
        self.model.fit(X, y)
        return self
    
    def predict(self, X):
    
        if isinstance(X, list):
            X = np.array(X, dtype=float)

        # If it's a DataFrame, get values
        elif hasattr(X, 'values'):
            X = X.values

        # Ensure 2D shape
        if len(X.shape) == 1:
            X = X.reshape(-1, 1)

        return self.model.predict(X)

class CategoricalForecaster:
    def __init__(self):
        self.model = KNeighborsClassifier(n_neighbors=5)
    
    def train(self, X, y):
        """Train the categorical forecasting model"""
        # Ensure X is 2D
        if hasattr(X, 'values'):
            X = X.values
        
        if len(X.shape) == 1:
            X = X.reshape(-1, 1)
        
        # Convert y to string labels for classification
        y_labels = y.astype(str)
        self.model.fit(X, y_labels)
        return self
    
    def predict(self, X):
        """Make predictions using the trained model"""
        if isinstance(X, list):
           X = np.array(X, dtype=float)
        elif hasattr(X, 'values'):
              X = X.values

        if len(X.shape) == 1:
            X = X.reshape(-1, 1)

        return self.model.predict(X)
def train_model(X, y, model_type, dep_type):
    """
    Train model based on type and data
    X: independent variables (DataFrame or Series)
    y: dependent variable (Series)
    model_type: 'linear', 'polynomial', 'multiple', or 'knn'
    dep_type: 'numeric' or 'categorical'
    """
    if dep_type == 'numeric':
        forecaster = NumericForecaster(model_type)
    else:
        forecaster = CategoricalForecaster()
    
    forecaster.train(X, y)
    return forecaster
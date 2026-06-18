import numpy as np
from sklearn.ensemble import IsolationForest


class FraudDetector:

    def __init__(self):
        self.model = IsolationForest(contamination=0.1, random_state=42)

    def train(self, claim_data):

        if len(claim_data) < 5:
            return

        X = np.array(claim_data)
        self.model.fit(X)

    def predict(self, claim):

        prediction = self.model.predict([claim])

        if prediction[0] == -1:
            return True

        return False
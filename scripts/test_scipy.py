import numpy as np
from scipy.optimize import curve_fit

def model(x, a, b):
    return a * x + b

x = np.array([1, 2, 3, 4])
y = np.array([3, 5, 7, 9])

parameters, covariance = curve_fit(model, x, y)

print(parameters)

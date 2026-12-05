import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df = pd.read_csv("data/Customer-Churn.csv")

# df['TotalCharges'] = pd.to_numeric(
#     df['TotalCharges'],
#     errors='coerce'
# )

print(df.info())

print("="*50)
print("="*50)

print(df.head())

print("="*50)
print("="*50)

print(df.describe())    

print("="*50)
print("="*50)

print(df.duplicated().sum())

print("="*50)
print("="*50)

print((df == '').sum())

print("="*50)
print("="*50)

print((df['TotalCharges'] == '').sum())

print("="*50)
print("="*50)

print(df.apply(
    lambda col: col.astype('string').str.strip().eq('').sum()
))

print("="*50)
print("="*50)

# mean = df['TotalCharges'].mean()

# print(df[
#     df['TotalCharges'].astype('string').str.strip().eq('').fillna(mean)
# ])

# print(df.shape)


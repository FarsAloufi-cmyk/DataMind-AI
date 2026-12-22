
from pathlib import Path
import pandas as pd


# Dataset path
DATA_PATH = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "raw"
    / "archive"
    / "Sample - Superstore.csv"
)


# Load dataset
df = pd.read_csv(DATA_PATH, encoding="cp1252")


# Display dataset information
print("\n--- DATASET SHAPE ---")
print(df.shape)

print("\n--- COLUMN NAMES ---")
print(df.columns.tolist())

print("\n--- DATA TYPES ---")
print(df.dtypes)

print("\n--- FIRST 5 ROWS ---")
print(df.head())

print("\n--- DATASET INFO ---")
df.info()

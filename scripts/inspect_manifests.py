import pandas as pd

df_in = pd.read_csv('data/processed/dataset_manifest.csv')
print("=== In-Domain Manifest (dataset_manifest.csv) ===")
print("Total rows:", len(df_in))
print("Splits:\n", df_in['split'].value_counts())
print("Manipulations:\n", df_in['manipulation_type'].value_counts())

df_cross = pd.read_csv('data/processed/cross_dataset_manifest.csv')
print("\n=== Cross-Dataset Manifest (cross_dataset_manifest.csv) ===")
print("Total rows:", len(df_cross))
print("Classes:\n", df_cross['class_label'].value_counts())
print("Manipulations:\n", df_cross['manipulation_type'].value_counts())
print("Sources:\n", df_cross['dataset_source'].value_counts())

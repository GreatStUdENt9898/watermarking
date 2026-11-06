import pandas as pd

print("=== Research_Paper_Final/Data/experiment_results/TEST_BENCHMARK_LEADERBOARD.csv ===")
df = pd.read_csv("Research_Paper_Final/Data/experiment_results/TEST_BENCHMARK_LEADERBOARD.csv")
print(df.to_string())

print("\n=== benchmark_results/TEST_BENCHMARK_LEADERBOARD.csv ===")
try:
    df2 = pd.read_csv("benchmark_results/TEST_BENCHMARK_LEADERBOARD.csv")
    print(df2.to_string())
except Exception as e:
    print(e)

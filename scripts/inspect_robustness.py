import json
import csv

with open('benchmark_results/robustness/robustness_watermark_summary.json') as f:
    d = json.load(f)
    print(f'Total conditions in summary: {len(d)}')
    for item in d:
        print(f"{item.get('attack_name')}: BER={item.get('bit_error_rate')}, ext={item.get('extraction_success')}, sig={item.get('signature_verified')}, hash={item.get('integrity_matched')}")

print("\n--- benign results count ---")
with open('benchmark_results/robustness/robustness_benign_results.csv', 'r') as f:
    reader = list(csv.DictReader(f))
    print("benign results rows:", len(reader))
    if reader:
        print("keys:", list(reader[0].keys()))
        unique_samples = set(r.get('sample_id') or r.get('image_id') or r.get('image_path') for r in reader)
        print("unique samples:", len(unique_samples))

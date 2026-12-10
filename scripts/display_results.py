import json

with open("evaluation_results/expanded_watermarking_500_evaluation.json", "r", encoding="utf-8") as f:
    d = json.load(f)

print("=" * 80)
print("1. IMPERCEPTIBILITY & RUNTIME EFFICIENCY (TABLE 8)")
print("=" * 80)
imp_comb = d["imperceptibility_combined"]
print(f"Combined (N={imp_comb['psnr_db']['n']}):")
print(f"  PSNR: {imp_comb['psnr_db']['mean']} +/- {imp_comb['psnr_db']['std']} dB (Min: {imp_comb['psnr_db']['min']}, Max: {imp_comb['psnr_db']['max']}, 95% CI: [{imp_comb['psnr_db']['ci_95'][0]}, {imp_comb['psnr_db']['ci_95'][1]}])")
print(f"  SSIM: {imp_comb['ssim']['mean']} +/- {imp_comb['ssim']['std']} (Min: {imp_comb['ssim']['min']}, Max: {imp_comb['ssim']['max']}, 95% CI: [{imp_comb['ssim']['ci_95'][0]}, {imp_comb['ssim']['ci_95'][1]}])")

print("\nDataset Breakdown:")
for ds, val in d["imperceptibility_by_dataset"].items():
    print(f"  {ds} (N={val['psnr_db']['n']}): PSNR = {val['psnr_db']['mean']} +/- {val['psnr_db']['std']} dB | SSIM = {val['ssim']['mean']} +/- {val['ssim']['std']}")

print("\nTiming Efficiency (Table 8):")
for k, v in d["timing_efficiency"].items():
    print(f"  {k:16s}: {v['mean']:.2f} +/- {v['std']:.2f} ms (Range: [{v['min']:.2f}, {v['max']:.2f}] ms)")

print("\n" + "=" * 80)
print("2. CRYPTOGRAPHIC VERIFICATION (TABLES 9 & 10)")
print("=" * 80)
crypto = d["cryptographic_verification"]
for k, v in crypto.items():
    print(f"  {k:32s}: {v}")

print("\n" + "=" * 80)
print("3. BENIGN TRANSFORMATION STRESS-TESTING (TABLE 9 - 11 CONDITIONS)")
print("=" * 80)
for c in d["conditions_summary"]:
    cond = c["condition"]
    ber = f"{c['mean_ber']:.4f} +/- {c['std_ber']:.4f}"
    ext = f"{c['ext_success_count']:3d}/{c['completed_trials']} ({c['ext_recovery_rate_pct']:5.1f}%, 95% CI: [{c['ext_ci_95'][0]:.1f}%, {c['ext_ci_95'][1]:.1f}%])"
    sig = f"{c['sig_valid_count']:3d} ({c['sig_verification_rate_pct']:5.1f}%)"
    hsh = f"{c['hash_match_count']:3d} ({c['hash_match_rate_pct']:5.1f}%)"
    print(f"{cond:22s} | BER: {ber:17s} | Payload Ext: {ext:35s} | Sig: {sig:12s} | Hash: {hsh}")

print("\n" + "=" * 80)
print("4. JPEG Q85 DEEP-DIVE (PROFESSOR FOCUS)")
print("=" * 80)
q85 = next(c for c in d["conditions_summary"] if "Q85" in c["condition"])
print(f"Condition: {q85['condition']}")
print(f"Total Unique Images Evaluated: {q85['unique_n']}")
print(f"Completed Trials: {q85['completed_trials']}")
print(f"Watermark Extraction Successes: {q85['ext_success_count']} / {q85['completed_trials']} ({q85['ext_recovery_rate_pct']}%)")
print(f"Exact 95% Clopper-Pearson CI: [{q85['ext_ci_95'][0]}%, {q85['ext_ci_95'][1]}%]")
print(f"Signature Valid: {q85['sig_valid_count']} ({q85['sig_verification_rate_pct']}%)")
print("Dataset breakdown:")
for ds, val in q85["dataset_breakdown"].items():
    print(f"  {ds} (N={val['n']}): Recovery = {val['ext_success_count']}/{val['n']} ({val['ext_rate_pct']}%, 95% CI: [{val['ext_ci_95'][0]}%, {val['ext_ci_95'][1]}%]) | Mean BER = {val['mean_ber']}")

import json
with open("evaluation_results/comprehensive_model_audit_leaderboard.json") as f:
    data = json.load(f)
for d in data:
    print(f"{d['model_name']} ({d['architecture_family']}): tau={d['threshold_tau']}, tamper_dice={d['tamper_dice']}, tamper_iou={d['tamper_iou']}, tamper_recall={d['tamper_recall']}, tamper_precision={d['tamper_precision']}, test_dice_macro={d['test_dice_macro']}")

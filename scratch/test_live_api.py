import urllib.request
import json

res = urllib.request.urlopen("http://127.0.0.1:8088/api/benchmarks/leaderboard")
data = json.loads(res.read().decode())

print(f"Total models on live leaderboard: {len(data['leaderboard'])}")
print("-" * 105)
print(f"{'Model Key':24s} | {'Val Dice':<9s} | {'Val IoU':<9s} | {'Val F1':<9s} | {'Threshold':<9s} | {'Status':<12s} | {'Architecture'}")
print("-" * 105)

for item in data["leaderboard"]:
    d = f"{item['val_dice']:.4f}" if item['val_dice'] is not None else "N/A"
    iou = f"{item['val_iou']:.4f}" if item['val_iou'] is not None else "N/A"
    f1 = f"{item['val_f1']:.4f}" if item['val_f1'] is not None else "N/A"
    tau = f"{item['threshold']:.4f}" if item['threshold'] is not None else "N/A"
    print(f"{item['model_key']:24s} | {d:<9s} | {iou:<9s} | {f1:<9s} | {tau:<9s} | {item['status']:<12s} | {item['architecture']}")

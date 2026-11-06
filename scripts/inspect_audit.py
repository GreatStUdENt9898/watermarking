import json

with open('evaluation_results/comprehensive_model_audit_leaderboard.json') as f:
    d = json.load(f)

print(f"Total models in audit: {len(d)}")
for item in d:
    name = item.get('model_name')
    arch = item.get('architecture_family')
    ckpt = item.get('checkpoint_path')
    tau = item.get('calibrated_tau')
    dice = item.get('tamper_dice')
    iou = item.get('tamper_iou')
    rec = item.get('tamper_recall')
    prec = item.get('tamper_precision')
    spec = item.get('auth_specificity')
    print(f"Name: {name} | Arch: {arch} | Tau: {tau} | Dice: {dice} | IoU: {iou} | Rec: {rec} | Prec: {prec} | Spec: {spec} | Ckpt: {ckpt}")

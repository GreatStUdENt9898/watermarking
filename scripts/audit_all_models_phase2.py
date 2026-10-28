import sys
from pathlib import Path
sys.path.insert(0, str(Path(".").resolve()))

import torch
import torch.nn as nn
from src.models.registry import ModelRegistry
from src.training.losses import BCEDiceLoss, FocalTverskyLoss

print("=" * 80)
print("PHASE 2: RIGOROUS INDEPENDENT VERIFICATION OF ALL FORENSIC MODELS")
print("=" * 80)

models_to_test = [
    "mvss_net",
    "unet",
    "deeplab",
    "deeplabv3plus",
    "resnet_fcn",
    "transformer",
]

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"Testing Device: {device}\n")

results = {}

for model_key in models_to_test:
    print(f"Testing model: [{model_key.upper()}] ...")
    model_report = {}
    try:
        # 1. Instantiation
        model = ModelRegistry.create(model_key).to(device)
        model_report["instantiation"] = "SUCCESS"
        total_params = sum(p.numel() for p in model.parameters())
        trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
        model_report["total_params"] = total_params
        model_report["trainable_params"] = trainable_params

        # 2. Forward pass with dummy input (1, 3, 128, 128)
        dummy_input = torch.randn(2, 3, 128, 128, device=device)
        model.train()
        raw_output = model(dummy_input)

        # Output shape check
        if isinstance(raw_output, dict):
            raw_tensor = raw_output.get("out", raw_output.get("logits", None))
        elif isinstance(raw_output, (tuple, list)):
            raw_tensor = raw_output[0]
        else:
            raw_tensor = raw_output

        model_report["forward_shape"] = list(raw_tensor.shape)
        model_report["has_nan"] = bool(torch.isnan(raw_tensor).any().item())
        model_report["has_inf"] = bool(torch.isinf(raw_tensor).any().item())

        # 3. Probability prediction check
        model.eval()
        with torch.no_grad():
            prob_output = model.predict_probability(dummy_input)
            model_report["prob_shape"] = list(prob_output.shape)
            prob_min = prob_output.min().item()
            prob_max = prob_output.max().item()
            model_report["prob_range"] = (round(prob_min, 4), round(prob_max, 4))
            model_report["prob_valid"] = (prob_min >= 0.0 and prob_max <= 1.0)

        # 4. Backward pass & Gradient flow check
        model.train()
        dummy_mask = torch.randint(0, 2, (2, 1, 128, 128), dtype=torch.float32, device=device)
        criterion = FocalTverskyLoss(alpha=0.3, beta=0.7, gamma=0.75)
        loss = criterion(raw_tensor, dummy_mask)
        loss.backward()

        grad_params = [name for name, p in model.named_parameters() if p.grad is not None and p.grad.abs().sum() > 0]
        grad_ratio = len(grad_params) / len(list(model.parameters()))
        model_report["loss_value"] = round(loss.item(), 4)
        model_report["grad_flow_ratio"] = round(grad_ratio, 4)
        model_report["grad_flow_healthy"] = grad_ratio > 0.5

        # 5. Checkpoint loading test
        # Check both benchmark_results and experiments/checkpoints_retrained
        ckpts = [
            Path(f"experiments/checkpoints_retrained/{model_key}_retrained/best.pt"),
            Path(f"benchmark_results/checkpoints/{model_key}/best.pt"),
            Path(f"experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt") if model_key == "mvss_net" else None,
        ]
        loaded_ckpts = []
        for c in ckpts:
            if c and c.exists():
                try:
                    ckpt_data = torch.load(c, map_location=device, weights_only=False)
                    st = ckpt_data.get("model_state_dict", ckpt_data)
                    if hasattr(model, "load_checkpoint_weights"):
                        model.load_checkpoint_weights(st)
                    else:
                        model.load_state_dict(st, strict=False)
                    loaded_ckpts.append(str(c))
                except Exception as ce:
                    loaded_ckpts.append(f"FAILED {c}: {ce}")
        model_report["loaded_checkpoints"] = loaded_ckpts

        print(f"  => {model_key}: Params={total_params:,}, Forward={raw_tensor.shape}, Probs={model_report['prob_range']}, Grads={model_report['grad_flow_ratio']*100:.1f}%, Checkpoints={len(loaded_ckpts)}")

    except Exception as e:
        model_report["error"] = str(e)
        print(f"  => FAILED: {model_key}: {e}")

    results[model_key] = model_report

print("\n" + "=" * 80)
print("AUDIT SUMMARY TABLE:")
print("=" * 80)
for k, r in results.items():
    print(f"Model: {k:15} | Params: {r.get('total_params', 0):10,} | Probs in [0,1]: {r.get('prob_valid', False)} | Grads OK: {r.get('grad_flow_healthy', False)} | Checkpoints: {len(r.get('loaded_checkpoints', []))}")

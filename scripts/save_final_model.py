"""Train và lưu trọng số mô hình cuối: dual-encoder trên toàn bộ A, mỗi seed một file.

Input: config context_ab (seeds trong dual_encoder.seeds). Output: <out_dir>/final/dual_s<seed>.pt gồm trọng số,
cấu hình, số epoch và trọng số gộp. Vì sao kiểm tra lại: nếu đã có điểm query B trong exp_dual thì điểm của file vừa
lưu (đọc lại từ đĩa) phải trùng, để chắc bản lưu đúng là mô hình đã báo cáo.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.exp_dual_tuning import BASE, job_path, read_job  # noqa: E402
from src.ab_experiment import FROZEN_EPOCHS, FROZEN_WEIGHTS, load_ab  # noqa: E402
from src.dual_encoder import DualEncoder, DualEncoderConfig, train_dual_encoder  # noqa: E402

TOLERANCE = 1e-3


def load_model(path: Path) -> DualEncoder:
    saved = torch.load(path, map_location="cpu", weights_only=True)
    model = DualEncoder(saved["dim"], DualEncoderConfig(**saved["config"]))
    model.load_state_dict(saved["state"])
    return model.eval()


def main() -> None:
    parser = argparse.ArgumentParser(description="Lưu trọng số mô hình cuối")
    parser.add_argument("--config", default="configs/context_ab.yaml")
    args = parser.parse_args()
    data = load_ab(args.config)
    out_dir, split = Path(data.cfg["data"]["out_dir"]), data.final_data()
    (out_dir / "final").mkdir(parents=True, exist_ok=True)
    for seed in data.cfg["dual_encoder"]["seeds"]:
        cfg = data.dual_config(int(seed))
        trained = train_dual_encoder(split.train_contexts, split.train_meme_idx, split.train_groups, split.memes, cfg,
                                     fixed_epochs=FROZEN_EPOCHS)
        path = out_dir / "final" / f"dual_s{seed}.pt"
        torch.save({"state": trained.model.state_dict(), "config": asdict(cfg), "dim": split.memes.shape[1],
                    "epochs": FROZEN_EPOCHS, "fusion": FROZEN_WEIGHTS.to_dict()}, path)
        note = "không có điểm cũ để so"
        if job_path(out_dir / "exp_dual", BASE, int(seed), "B").is_file():
            with torch.no_grad():
                scores = load_model(path).score(torch.as_tensor(split.val_contexts), torch.as_tensor(split.memes)).numpy()
            gap = float(np.abs(scores - read_job(out_dir / "exp_dual", BASE, int(seed), "B")[0]).max())
            if gap > TOLERANCE:
                raise RuntimeError(f"seed {seed}: điểm lệch {gap:.4f} so với lần báo cáo")
            note = f"khớp điểm đã báo cáo (lệch tối đa {gap:.1e})"
        print(f"{path}: {note}", flush=True)


if __name__ == "__main__":
    main()

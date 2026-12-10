#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import pearsonr, spearmanr
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
    r2_score,
    roc_auc_score,
)
from transformers import AutoModel, AutoTokenizer


CHECKPOINT = "DeepChem/ChemBERTa-77M-MTR"


def embeddings(smiles, tokenizer, model, batch_size, cache_path):
    if cache_path.exists():
        return np.load(cache_path)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()
    output = []
    started = time.time()
    with torch.no_grad():
        for start in range(0, len(smiles), batch_size):
            batch = list(smiles[start:start + batch_size])
            inputs = tokenizer(batch, padding=True, truncation=True, max_length=128, return_tensors="pt")
            inputs = {key: value.to(device) for key, value in inputs.items()}
            states = model(**inputs).last_hidden_state
            mask = inputs["attention_mask"].unsqueeze(-1).float()
            pooled = (states * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)
            output.append(pooled.detach().cpu().numpy())
    result = np.vstack(output)
    np.save(cache_path, result)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--out", default="models/phase5")
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(CHECKPOINT)
    model = AutoModel.from_pretrained(CHECKPOINT)
    report = {
        "checkpoint": CHECKPOINT,
        "transformers_version": __import__("transformers").__version__,
        "torch_version": torch.__version__,
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "cuda_available": torch.cuda.is_available(),
        "batch_size": args.batch_size,
        "pooling": "attention-mask mean pooling",
        "fine_tuned": False,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }

    ames = pd.read_csv("data/splits/phase4/AMES_SCAFFOLD_SPLIT_V2.csv")
    ames_embeddings = embeddings(
        ames["canonical_smiles"].tolist(),
        tokenizer,
        model,
        args.batch_size,
        out / "ames_chemberta_frozen_embeddings.npy",
    )
    ames_train = ames["partition"].isin(["train", "validation"]).to_numpy()
    ames_test = ames["partition"].eq("test").to_numpy()
    y = ames["label"].to_numpy(dtype=int)
    classifier = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
    classifier.fit(ames_embeddings[ames_train], y[ames_train])
    probability = classifier.predict_proba(ames_embeddings[ames_test])[:, 1]
    prediction = (probability >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y[ames_test], prediction, labels=[0, 1]).ravel()
    report["ames"] = {
        "train_rows": int(ames_train.sum()),
        "test_rows": int(ames_test.sum()),
        "embedding_dimension": int(ames_embeddings.shape[1]),
        "roc_auc": float(roc_auc_score(y[ames_test], probability)),
        "pr_auc": float(average_precision_score(y[ames_test], probability)),
        "accuracy": float(accuracy_score(y[ames_test], prediction)),
        "precision": float(precision_score(y[ames_test], prediction, zero_division=0)),
        "recall": float(recall_score(y[ames_test], prediction, zero_division=0)),
        "f1": float(f1_score(y[ames_test], prediction)),
        "sensitivity": float(recall_score(y[ames_test], prediction, pos_label=1)),
        "specificity": float(recall_score(y[ames_test], prediction, pos_label=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "test_sample_ids": ames.loc[ames_test, "sample_id"].tolist(),
    }
    __import__("joblib").dump(classifier, out / "phase5_ames_chemberta_frozen_downstream.joblib")

    ic50 = pd.read_csv("data/splits/phase4/IC50_SCAFFOLD_SPLIT_V2.csv")
    ic50_embeddings = embeddings(
        ic50["canonical_smiles"].tolist(),
        tokenizer,
        model,
        args.batch_size,
        out / "ic50_chemberta_frozen_embeddings.npy",
    )
    ic50_train = ic50["partition"].isin(["train", "validation"]).to_numpy()
    ic50_test = ic50["partition"].eq("test").to_numpy()
    target = ic50["target_value"].to_numpy(dtype=float)
    regressor = Ridge(alpha=1.0)
    regressor.fit(ic50_embeddings[ic50_train], target[ic50_train])
    predicted = regressor.predict(ic50_embeddings[ic50_test])
    actual = target[ic50_test]
    report["ic50"] = {
        "train_rows": int(ic50_train.sum()),
        "test_rows": int(ic50_test.sum()),
        "embedding_dimension": int(ic50_embeddings.shape[1]),
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(mean_squared_error(actual, predicted) ** 0.5),
        "r2": float(r2_score(actual, predicted)),
        "pearson": float(pearsonr(actual, predicted).statistic),
        "spearman": float(spearmanr(actual, predicted).statistic),
        "test_sample_ids": ic50.loc[ic50_test, "sample_id"].tolist(),
    }
    __import__("joblib").dump(regressor, out / "phase5_ic50_chemberta_frozen_downstream.joblib")
    (out / "CHEMBERTA_PHASE5_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

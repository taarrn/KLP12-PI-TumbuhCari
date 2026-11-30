"""Gabungkan label lama dengan kandidat baru hasil `python run.py pool`.
   python merge_judgments.py   ->  evaluation/judgments_merge.csv
Baris lama membawa label-nya; baris baru dibiarkan kosong untuk kalian labeli (1/0)."""
import pandas as pd

OLD, NEW, OUT = "evaluation/judgments.csv", "evaluation/judgments_template.csv", "evaluation/judgments_merge.csv"
old, new = pd.read_csv(OLD), pd.read_csv(NEW)
key = lambda df: list(zip(df["query"], df["doc_id"].astype(int)))
have = set(key(old))
fresh = new[[k not in have for k in key(new)]].copy()
fresh["relevant"] = ""
out = pd.concat([old, fresh], ignore_index=True)
order = {q: i for i, q in enumerate(dict.fromkeys(list(new["query"]) + list(old["query"])))}
out = out.sort_values(by="query", key=lambda s: s.map(order), kind="stable")
out.to_csv(OUT, index=False, encoding="utf-8-sig")
blank = out["relevant"].isna() | (out["relevant"].astype(str).str.strip() == "")
print(f"{len(out) - blank.sum()} label lama dipertahankan, {blank.sum()} baris baru perlu dilabeli.")
print(f"Isi kolom 'relevant' (1/0) pada baris kosong di {OUT}, lalu simpan sebagai {OLD}")
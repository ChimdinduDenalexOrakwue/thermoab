#!/usr/bin/env python3
"""Extract frozen foundation-model embeddings and zero-shot evolutionary log-likelihoods
for all unique antibody (VH, VL) sequences across GDPa1, Jain 2017, Jain 2024, Jetha 2019,
and Garbinski 2023.

Models:
  1. ESM-2 650M (facebook/esm2_t33_650M_UR50D)
  2. AbLang2-paired (Olsen et al. 2024, ablang2)
  3. AntiBERTa2 (alchemab/antiberta2) or AbLang1 (heavy+light)

Saves deduplicated embedding matrices and index map under data/processed/embeddings/.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from thermoab.numbering import segment_vh, segment_vl

PROC_DIR = ROOT / "data" / "processed"
FLAB_DIR = ROOT / "data" / "raw" / "flab"
EMB_DIR = PROC_DIR / "embeddings"
EMB_DIR.mkdir(parents=True, exist_ok=True)


def collect_unique_antibodies() -> pd.DataFrame:
    """Collect deduplicated (vh, vl) pairs across all public clinical datasets."""
    pairs = []
    gdpa = pd.read_csv(PROC_DIR / "gdpa1_clean.csv")
    for h, l in zip(gdpa["vh"], gdpa["vl"]):
        pairs.append((h.strip(), l.strip()))

    for name in ("jain2017_clean.csv", "jain2024_clean.csv"):
        df = pd.read_csv(PROC_DIR / name)
        for h, l in zip(df["vh"], df["vl"]):
            pairs.append((str(h).strip(), str(l).strip()))

    for fname in ("jetha2019homology_RT.csv", "garbinski2023_tm1.csv", "garbinski2023_exp.csv", "kraft2019herapin_relrt.csv"):
        df = pd.read_csv(FLAB_DIR / fname)
        for h, l in zip(df["heavy"], df["light"]):
            pairs.append((str(h).strip(), str(l).strip()))

    seen = {}
    uniq = []
    for h, l in pairs:
        if (h, l) not in seen:
            seen[(h, l)] = len(uniq)
            uniq.append({"idx": len(uniq), "vh": h, "vl": l})
    df_u = pd.DataFrame(uniq)
    df_u.to_csv(EMB_DIR / "unique_antibodies.csv", index=False)
    return df_u


def get_device() -> str:
    if torch.backends.mps.is_available():
        return "mps"
    if torch.cuda.is_available():
        return "cuda"
    return "cpu"


def extract_esm2(df_u: pd.DataFrame, model_id: str = "facebook/esm2_t33_650M_UR50D", tag: str = "esm2_650m") -> None:
    out_npz = EMB_DIR / f"{tag}.npz"
    if out_npz.exists():
        print(f"[skip] {out_npz} already exists")
        return
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    device = get_device()
    t0 = time.perf_counter()
    print(f"Loading {model_id} on {device}...")
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForMaskedLM.from_pretrained(model_id)
    model.eval().to(device)

    n = len(df_u)
    dim = model.config.hidden_size
    vh_emb = np.zeros((n, dim), dtype=np.float32)
    vl_emb = np.zeros((n, dim), dtype=np.float32)
    cdr_emb = np.zeros((n, dim), dtype=np.float32)
    fr_emb = np.zeros((n, dim), dtype=np.float32)
    ll_vh = np.zeros(n, dtype=np.float32)
    ll_vl = np.zeros(n, dtype=np.float32)
    ll_fr = np.zeros(n, dtype=np.float32)
    ll_cdr = np.zeros(n, dtype=np.float32)

    def encode_chains(seqs: List[str], is_heavy: bool, batch_size: int = 16):
        embs = np.zeros((len(seqs), dim), dtype=np.float32)
        c_embs = np.zeros((len(seqs), dim), dtype=np.float32)
        f_embs = np.zeros((len(seqs), dim), dtype=np.float32)
        lls = np.zeros(len(seqs), dtype=np.float32)
        lls_fr = np.zeros(len(seqs), dtype=np.float32)
        lls_cdr = np.zeros(len(seqs), dtype=np.float32)

        masks = [
            np.array(segment_vh(s).cdr_mask() if is_heavy else segment_vl(s).cdr_mask(), dtype=bool)
            for s in seqs
        ]

        for start in range(0, len(seqs), batch_size):
            batch = seqs[start : start + batch_size]
            enc = tokenizer(batch, return_tensors="pt", padding=True, add_special_tokens=True)
            input_ids = enc["input_ids"].to(device)
            attn_mask = enc["attention_mask"].to(device)
            with torch.no_grad():
                out = model(input_ids=input_ids, attention_mask=attn_mask, output_hidden_states=True)
                hidden = out.hidden_states[-1]  # (B, T, D)
                logp = F.log_softmax(out.logits.float(), dim=-1)
                tok_ll = logp.gather(-1, input_ids.unsqueeze(-1)).squeeze(-1)  # (B, T)

            hidden_np = hidden.float().cpu().numpy()
            ll_np = tok_ll.cpu().numpy()
            for bi, seq in enumerate(batch):
                idx = start + bi
                L = len(seq)
                # ESM tokens: index 0 is <cls>, 1..L are amino acids, L+1 is <eos>
                h_res = hidden_np[bi, 1 : L + 1, :]
                l_res = ll_np[bi, 1 : L + 1]
                cm = masks[idx][:L]
                embs[idx] = h_res.mean(axis=0)
                c_embs[idx] = h_res[cm].mean(axis=0) if cm.any() else h_res.mean(axis=0)
                f_embs[idx] = h_res[~cm].mean(axis=0) if (~cm).any() else h_res.mean(axis=0)
                lls[idx] = float(l_res.mean())
                lls_cdr[idx] = float(l_res[cm].mean()) if cm.any() else float(l_res.mean())
                lls_fr[idx] = float(l_res[~cm].mean()) if (~cm).any() else float(l_res.mean())
        return embs, c_embs, f_embs, lls, lls_fr, lls_cdr

    vh_emb, vh_cdr_e, vh_fr_e, ll_vh, ll_fr_h, ll_cdr_h = encode_chains(df_u["vh"].tolist(), is_heavy=True)
    vl_emb, vl_cdr_e, vl_fr_e, ll_vl, ll_fr_l, ll_cdr_l = encode_chains(df_u["vl"].tolist(), is_heavy=False)
    cdr_emb = 0.5 * (vh_cdr_e + vl_cdr_e)
    fr_emb = 0.5 * (vh_fr_e + vl_fr_e)
    ll_fr = 0.5 * (ll_fr_h + ll_fr_l)
    ll_cdr = 0.5 * (ll_cdr_h + ll_cdr_l)

    np.savez_compressed(
        out_npz,
        vh_emb=vh_emb,
        vl_emb=vl_emb,
        cdr_emb=cdr_emb,
        fr_emb=fr_emb,
        ll_vh=ll_vh,
        ll_vl=ll_vl,
        ll_fr=ll_fr,
        ll_cdr=ll_cdr,
    )
    print(f"Saved {out_npz} ({n} antibodies, dim={dim}) in {time.perf_counter()-t0:.1f}s")


def extract_ablang2(df_u: pd.DataFrame) -> None:
    out_npz = EMB_DIR / "ablang2_paired.npz"
    if out_npz.exists():
        print(f"[skip] {out_npz} already exists")
        return
    import ablang2

    device = get_device()
    t0 = time.perf_counter()
    print(f"Loading ablang2-paired on {device}...")
    ab = ablang2.pretrained(model_to_use="ablang2-paired", device=device)

    n = len(df_u)
    seqs = [[h, l] for h, l in zip(df_u["vh"], df_u["vl"])]
    seq_emb = ab(seqs, mode="seqcoding", batch_size=32)
    res_embs = ab(seqs, mode="rescoding", batch_size=32)
    dim = seq_emb.shape[1]

    vh_emb = np.zeros((n, dim), dtype=np.float32)
    vl_emb = np.zeros((n, dim), dtype=np.float32)
    cdr_emb = np.zeros((n, dim), dtype=np.float32)
    fr_emb = np.zeros((n, dim), dtype=np.float32)
    ll_fv = np.zeros(n, dtype=np.float32)
    ll_fr = np.zeros(n, dtype=np.float32)
    ll_cdr = np.zeros(n, dtype=np.float32)
    ll_h3 = np.zeros(n, dtype=np.float32)

    # Extract region-pooled residue embeddings & unmasked log-likelihood directly from AbLang2
    model = ab.AbLang
    tokenizer = ab.tokenizer
    model.eval()
    aa_to_tok = tokenizer.aa_to_token

    for i, (h, l) in enumerate(seqs):
        rh = segment_vh(h)
        rl = segment_vl(l)
        cm_h = np.array(rh.cdr_mask(), dtype=bool)
        h3_h = np.array(rh.cdr3_mask(), dtype=bool)
        cm_l = np.array(rl.cdr_mask(), dtype=bool)

        # rescoding returns array of shape (len(h)+len(l)+special, D) or (len(h)+len(l)+1, D)
        arr = np.asarray(res_embs[i], dtype=np.float32)
        # Verify exact token layout via tokenizer on single sequence
        toks = tokenizer([[h, l]], pad=True, w_extra_tkns=True, device=device)
        with torch.no_grad():
            rep = model.AbRep(toks).last_hidden_states[0]  # (T, D)
            logits = model.AbHead(rep.unsqueeze(0))[0]     # (T, V)
            logp = F.log_softmax(logits.float(), dim=-1)
            tok_ids = toks[0]
            tok_ll = logp.gather(-1, tok_ids.unsqueeze(-1)).squeeze(-1).cpu().numpy()
            rep_np = rep.float().cpu().numpy()

        # Locate H and L residues inside tokenized string (format: <h> + H + </h> + | + <l> + L + </l> or similar)
        # Find exact non-special positions matching lengths len(h) and len(l)
        t_list = tok_ids.cpu().tolist()
        h_ids = [aa_to_tok.get(aa, aa_to_tok.get("X", 20)) for aa in h]
        l_ids = [aa_to_tok.get(aa, aa_to_tok.get("X", 20)) for aa in l]
        # Find exact subarray offsets
        h_start = next((k for k in range(len(t_list) - len(h_ids) + 1) if t_list[k : k + len(h_ids)] == h_ids), 1)
        l_start = next((k for k in range(h_start + len(h_ids), len(t_list) - len(l_ids) + 1) if t_list[k : k + len(l_ids)] == l_ids), h_start + len(h_ids) + 1)

        rep_h = rep_np[h_start : h_start + len(h)]
        rep_l = rep_np[l_start : l_start + len(l)]
        ll_h = tok_ll[h_start : h_start + len(h)]
        ll_l = tok_ll[l_start : l_start + len(l)]

        vh_emb[i] = rep_h.mean(axis=0)
        vl_emb[i] = rep_l.mean(axis=0)
        rep_cdr = np.concatenate([rep_h[cm_h], rep_l[cm_l]], axis=0)
        rep_fr = np.concatenate([rep_h[~cm_h], rep_l[~cm_l]], axis=0)
        cdr_emb[i] = rep_cdr.mean(axis=0)
        fr_emb[i] = rep_fr.mean(axis=0)

        ll_all = np.concatenate([ll_h, ll_l])
        cm_all = np.concatenate([cm_h, cm_l])
        ll_fv[i] = float(ll_all.mean())
        ll_cdr[i] = float(ll_all[cm_all].mean())
        ll_fr[i] = float(ll_all[~cm_all].mean())
        ll_h3[i] = float(ll_h[h3_h].mean()) if h3_h.any() else float(ll_h.mean())

    np.savez_compressed(
        out_npz,
        seq_emb=np.asarray(seq_emb, dtype=np.float32),
        vh_emb=vh_emb,
        vl_emb=vl_emb,
        cdr_emb=cdr_emb,
        fr_emb=fr_emb,
        ll_fv=ll_fv,
        ll_fr=ll_fr,
        ll_cdr=ll_cdr,
        ll_h3=ll_h3,
    )
    print(f"Saved {out_npz} ({n} antibodies, dim={dim}) in {time.perf_counter()-t0:.1f}s")


def extract_ablang2_masked_pll(df_u: pd.DataFrame, chunk_size: int = 64) -> None:
    """Compute exact single-site masked pseudo-log-likelihood (PLL) from AbLang2-paired.

    Masks each VH and VL amino-acid position individually (batched in chunks of `chunk_size`
    for speed without approximation) and computes exact per-region mean log P(x_i | x_{-i})
    across Fv, VH, VL, framework, CDRs, and CDR-H3.
    """
    out_npz = EMB_DIR / "ablang2_masked_pll.npz"
    if out_npz.exists():
        print(f"[skip] {out_npz} already exists")
        return
    import ablang2

    device = get_device()
    t0 = time.perf_counter()
    print(f"Computing exact single-site masked AbLang2 PLL on {device}...")
    ab = ablang2.pretrained(model_to_use="ablang2-paired", device=device)
    model = ab.AbLang
    tokenizer = ab.tokenizer
    model.eval()
    mask_id = ab.hparams.mask_tkn
    aa_to_tok = tokenizer.aa_to_token

    n = len(df_u)
    pll_fv = np.zeros(n, dtype=np.float32)
    pll_fr = np.zeros(n, dtype=np.float32)
    pll_cdr = np.zeros(n, dtype=np.float32)
    pll_h3 = np.zeros(n, dtype=np.float32)
    pll_vh = np.zeros(n, dtype=np.float32)
    pll_vl = np.zeros(n, dtype=np.float32)

    for i, r in df_u.iterrows():
        h, l = r["vh"], r["vl"]
        rh = segment_vh(h)
        rl = segment_vl(l)
        cm_h = np.array(rh.cdr_mask(), dtype=bool)
        h3_h = np.array(rh.cdr3_mask(), dtype=bool)
        cm_l = np.array(rl.cdr_mask(), dtype=bool)

        toks = tokenizer([[h, l]], pad=True, w_extra_tkns=True, device=device)
        t_list = toks[0].cpu().tolist()
        h_ids = [aa_to_tok.get(aa, aa_to_tok.get("X", 20)) for aa in h]
        l_ids = [aa_to_tok.get(aa, aa_to_tok.get("X", 20)) for aa in l]
        h_start = next((k for k in range(len(t_list) - len(h_ids) + 1) if t_list[k : k + len(h_ids)] == h_ids), 1)
        l_start = next((k for k in range(h_start + len(h_ids), len(t_list) - len(l_ids) + 1) if t_list[k : k + len(l_ids)] == l_ids), h_start + len(h_ids) + 1)

        pos_indices = list(range(h_start, h_start + len(h))) + list(range(l_start, l_start + len(l)))
        pos_lls = np.zeros(len(pos_indices), dtype=np.float32)

        for s in range(0, len(pos_indices), chunk_size):
            sub_pos = pos_indices[s : s + chunk_size]
            bsz = len(sub_pos)
            batch_toks = toks.repeat(bsz, 1)
            orig_ids = torch.tensor([t_list[p] for p in sub_pos], device=device)
            for bi, p in enumerate(sub_pos):
                batch_toks[bi, p] = mask_id
            with torch.no_grad():
                logits = model(batch_toks)
                row_idx = torch.arange(bsz, device=device)
                col_idx = torch.tensor(sub_pos, device=device)
                logp = F.log_softmax(logits[row_idx, col_idx, :].float(), dim=-1)
                pos_lls[s : s + chunk_size] = logp[row_idx, orig_ids].cpu().numpy()

        ll_h = pos_lls[: len(h)]
        ll_l = pos_lls[len(h) :]
        cm_all = np.concatenate([cm_h, cm_l])
        pll_fv[i] = float(pos_lls.mean())
        pll_vh[i] = float(ll_h.mean())
        pll_vl[i] = float(ll_l.mean())
        pll_cdr[i] = float(pos_lls[cm_all].mean())
        pll_fr[i] = float(pos_lls[~cm_all].mean())
        pll_h3[i] = float(ll_h[h3_h].mean()) if h3_h.any() else float(ll_h.mean())

        if (i + 1) % 100 == 0 or (i + 1) == n:
            print(f"  Exact masked AbLang2 PLL: {i+1}/{n} ({time.perf_counter()-t0:.1f}s)")

    np.savez_compressed(
        out_npz,
        pll_fv=pll_fv,
        pll_vh=pll_vh,
        pll_vl=pll_vl,
        pll_fr=pll_fr,
        pll_cdr=pll_cdr,
        pll_h3=pll_h3,
    )
    print(f"Saved {out_npz} ({n} antibodies) in {time.perf_counter()-t0:.1f}s")


def extract_antiberta2(df_u: pd.DataFrame) -> None:
    out_npz = EMB_DIR / "antiberta2.npz"
    if out_npz.exists():
        print(f"[skip] {out_npz} already exists")
        return
    from transformers import AutoModelForMaskedLM, AutoTokenizer

    device = get_device()
    model_id = "alchemab/antiberta2"
    t0 = time.perf_counter()
    print(f"Loading {model_id} on {device}...")
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForMaskedLM.from_pretrained(model_id)
    model.eval().to(device)
    dim = model.config.hidden_size
    n = len(df_u)

    def encode(seqs: List[str], batch_size: int = 16):
        embs = np.zeros((len(seqs), dim), dtype=np.float32)
        lls = np.zeros(len(seqs), dtype=np.float32)
        for start in range(0, len(seqs), batch_size):
            batch = [" ".join(list(s)) for s in seqs[start : start + batch_size]]
            enc = tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=256)
            input_ids = enc["input_ids"].to(device)
            attn_mask = enc["attention_mask"].to(device)
            with torch.no_grad():
                out = model(input_ids=input_ids, attention_mask=attn_mask, output_hidden_states=True)
                hidden = out.hidden_states[-1]
                logp = F.log_softmax(out.logits.float(), dim=-1)
                tok_ll = logp.gather(-1, input_ids.unsqueeze(-1)).squeeze(-1)
            hidden_np = hidden.float().cpu().numpy()
            ll_np = tok_ll.cpu().numpy()
            mask_np = attn_mask.cpu().numpy()
            for bi in range(len(batch)):
                idx = start + bi
                valid = int(mask_np[bi].sum())
                # exclude [CLS] (0) and [SEP] (valid-1)
                sl = slice(1, max(2, valid - 1))
                embs[idx] = hidden_np[bi, sl].mean(axis=0)
                lls[idx] = float(ll_np[bi, sl].mean())
        return embs, lls

    vh_emb, ll_vh = encode(df_u["vh"].tolist())
    vl_emb, ll_vl = encode(df_u["vl"].tolist())
    np.savez_compressed(out_npz, vh_emb=vh_emb, vl_emb=vl_emb, ll_vh=ll_vh, ll_vl=ll_vl)
    print(f"Saved {out_npz} ({n} antibodies, dim={dim}) in {time.perf_counter()-t0:.1f}s")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=["esm2_650m", "ablang2", "ablang2_pll", "antiberta2"])
    args = parser.parse_args()
    df_u = collect_unique_antibodies()
    print(f"Collected {len(df_u)} unique (VH, VL) antibodies across all public benchmarks.")
    for m in args.models:
        if m == "esm2_650m":
            extract_esm2(df_u, "facebook/esm2_t33_650M_UR50D", "esm2_650m")
        elif m == "ablang2":
            extract_ablang2(df_u)
        elif m == "ablang2_pll":
            extract_ablang2_masked_pll(df_u)
        elif m == "antiberta2":
            extract_antiberta2(df_u)


if __name__ == "__main__":
    main()

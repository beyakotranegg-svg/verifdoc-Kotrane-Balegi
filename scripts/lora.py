"""Lot 3.3 : LoRA écrit à la main (boucle PyTorch, sans peft) sur SmolLM2-360M-Instruct.

But : que le modèle réponde toujours par un JSON {reponse, symboles, code}.
- adaptateurs de rang r sur q_proj, k_proj, v_proj, o_proj de chaque couche (poids de base gelés) ;
- perte calculée seulement sur les tokens de la réponse de l'assistant ;
- 10 % de data/lora/train.jsonl tenus à part pour la perte de validation (graine 42) ;
- génération gloutonne sur les 30 exemples de data/lora/test.jsonl avant et après adaptation,
  écrite dans resultats/format.jsonl (à évaluer avec `evaluer.py format --bib simpy`).

L'adaptateur est sauvé dans sorties_lora/ (ignoré par git).

    python scripts/lora.py                    # tout (CPU, environ une heure)
    python scripts/lora.py --etapes-max 3 --n-test 2 --sortie-format /tmp/f.jsonl   # essai rapide
"""
import argparse
import json
import math
import platform
import random
import time
from pathlib import Path

import torch
from huggingface_hub import snapshot_download
from torch import nn
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL = "HuggingFaceTB/SmolLM2-360M-Instruct"
REV = "a10cc1512eabd3dde888204e902eca88bddb4951"
CIBLES = ("q_proj", "k_proj", "v_proj", "o_proj")


class LoRALinear(nn.Module):
    """y = W x + (alpha / r) * B A x, avec W gelée, A (r x d_in) aléatoire, B (d_out x r) nulle."""

    def __init__(self, base: nn.Linear, r: int, alpha: float, dropout: float):
        super().__init__()
        self.base = base
        for p in self.base.parameters():
            p.requires_grad_(False)
        self.A = nn.Parameter(torch.empty(r, base.in_features))
        self.B = nn.Parameter(torch.zeros(base.out_features, r))
        nn.init.kaiming_uniform_(self.A, a=math.sqrt(5))
        self.echelle = alpha / r
        self.dropout = nn.Dropout(dropout)

    def forward(self, x):
        return self.base(x) + (self.dropout(x) @ self.A.T @ self.B.T) * self.echelle


DEVICE = "cpu"


def ajouter_lora(model, r, alpha, dropout):
    for p in model.parameters():
        p.requires_grad_(False)
    adaptees = []
    for nom, module in list(model.named_modules()):
        for cible in CIBLES:
            enfant = getattr(module, cible, None)
            if isinstance(enfant, nn.Linear):
                setattr(module, cible, LoRALinear(enfant, r, alpha, dropout))
                adaptees.append((f"{nom}.{cible}", enfant.in_features, enfant.out_features))
    return adaptees


def calcul_main(cfg, r):
    """r (d_in + d_out) par matrice adaptée, à partir de config.json seulement."""
    h = cfg.hidden_size
    kv = cfg.num_key_value_heads * (h // cfg.num_attention_heads)
    par_couche = {"q_proj": r * (h + h), "k_proj": r * (h + kv), "v_proj": r * (h + kv), "o_proj": r * (h + h)}
    return {"d_model": h, "d_kv": kv, "couches": cfg.num_hidden_layers, "par_matrice": par_couche,
            "par_couche": sum(par_couche.values()), "total": sum(par_couche.values()) * cfg.num_hidden_layers}


def lire(chemin):
    return [json.loads(l) for l in Path(chemin).read_text("utf-8").splitlines() if l.strip()]


def encoder(tok, messages):
    """ids et labels : -100 sur l'invite, ids sur la réponse de l'assistant (fin de tour comprise)."""
    invite = tok.apply_chat_template(messages[:-1], add_generation_prompt=True, tokenize=False)
    complet = tok.apply_chat_template(messages, tokenize=False)
    if not complet.startswith(invite):
        raise ValueError("Le gabarit de conversation ne prolonge pas l'invite")
    ids_invite = tok(invite, add_special_tokens=False)["input_ids"]
    ids = tok(complet, add_special_tokens=False)["input_ids"]
    if ids[:len(ids_invite)] != ids_invite:
        raise ValueError("Frontière de tokenisation inattendue entre invite et réponse")
    return ids, [-100] * len(ids_invite) + ids[len(ids_invite):]


def lots(exemples, taille, pad, melanger, rng):
    ordre = list(range(len(exemples)))
    if melanger:
        rng.shuffle(ordre)
    for i in range(0, len(ordre), taille):
        groupe = [exemples[j] for j in ordre[i:i + taille]]
        n = max(len(ids) for ids, _ in groupe)
        ids = torch.full((len(groupe), n), pad)
        lab = torch.full((len(groupe), n), -100)
        att = torch.zeros((len(groupe), n), dtype=torch.long)
        for k, (x, y) in enumerate(groupe):
            ids[k, :len(x)] = torch.tensor(x)
            lab[k, :len(y)] = torch.tensor(y)
            att[k, :len(x)] = 1
        yield ids.to(DEVICE), lab.to(DEVICE), att.to(DEVICE)


@torch.no_grad()
def perte_validation(model, exemples, taille, pad):
    model.eval()
    somme, n = 0.0, 0
    for ids, lab, att in lots(exemples, taille, pad, False, None):
        logits = model(input_ids=ids, attention_mask=att).logits[:, :-1]
        cible = lab[:, 1:]
        somme += nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)), cible.reshape(-1),
                                             ignore_index=-100, reduction="sum").item()
        n += (cible != -100).sum().item()
    model.train()
    return somme / n


@torch.no_grad()
def generer(model, tok, exemples, config, max_tokens):
    model.eval()
    lignes = []
    for i, e in enumerate(exemples):
        invite = tok.apply_chat_template(e["messages"][:-1], add_generation_prompt=True, return_tensors="pt",
                                         return_dict=True).to(DEVICE)
        t0 = time.perf_counter()
        out = model.generate(**invite, max_new_tokens=max_tokens, do_sample=False,
                             pad_token_id=tok.pad_token_id or tok.eos_token_id)
        lat = time.perf_counter() - t0
        nouveaux = out[0, invite["input_ids"].shape[1]:]
        sortie = tok.decode(nouveaux, skip_special_tokens=True).strip()
        lignes.append({"config": config, "id": e["id"], "type": e.get("type"), "sortie": sortie,
                       "tokens_sortie": int(nouveaux.shape[0]), "latence_s": round(lat, 2)})
        print(f"  {config} {i + 1}/{len(exemples)} ({lat:.1f} s)", flush=True)
    model.train()
    return lignes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--r", type=int, default=8)
    ap.add_argument("--alpha", type=float, default=16)
    ap.add_argument("--dropout", type=float, default=0.05)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--epoques", type=int, default=3)
    ap.add_argument("--lot", type=int, default=4)
    ap.add_argument("--eval-chaque", type=int, default=15, help="pas entre deux pertes de validation")
    ap.add_argument("--etapes-max", type=int, default=None)
    ap.add_argument("--n-test", type=int, default=None)
    ap.add_argument("--max-tokens", type=int, default=384)
    ap.add_argument("--graine", type=int, default=42)
    ap.add_argument("--cpu", action="store_true", help="forcer le CPU")
    ap.add_argument("--sortie-format", default=str(ROOT / "resultats/format.jsonl"))
    ap.add_argument("--sortie-pertes", default=str(ROOT / "resultats/lora_pertes.jsonl"))
    ap.add_argument("--sortie-info", default=str(ROOT / "resultats/lora_info.json"))
    a = ap.parse_args()

    random.seed(a.graine)
    torch.manual_seed(a.graine)
    rng = random.Random(a.graine)
    dossier = snapshot_download(MODEL, revision=REV, allow_patterns=["*.json", "model.safetensors", "*.txt"])
    tok = AutoTokenizer.from_pretrained(dossier)
    global DEVICE
    DEVICE = "cpu" if a.cpu or not torch.cuda.is_available() else "cuda"
    print("device :", DEVICE, torch.cuda.get_device_name(0) if DEVICE == "cuda" else "", flush=True)
    model = AutoModelForCausalLM.from_pretrained(dossier, dtype=torch.float32).to(DEVICE)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    total_base = sum(p.numel() for p in model.parameters())

    train = lire(ROOT / "data/lora/train.jsonl")
    test = lire(ROOT / "data/lora/test.jsonl")[:a.n_test]
    rng.shuffle(train)
    n_val = max(1, round(0.1 * len(train)))
    val, train = train[:n_val], train[n_val:]
    enc_train = [encoder(tok, e["messages"]) for e in train]
    enc_val = [encoder(tok, e["messages"]) for e in val]
    print(f"{len(enc_train)} exemples d'entraînement, {len(enc_val)} de validation, {len(test)} de test", flush=True)

    # 1) avant adaptation
    format_lignes = generer(model, tok, test, "smollm2-360m_base", a.max_tokens)
    perte_val_avant = perte_validation(model, enc_val, a.lot, pad)

    # 2) LoRA
    adaptees = ajouter_lora(model, a.r, a.alpha, a.dropout)
    model.to(DEVICE)  # les matrices A et B sont créées sur CPU
    entrainables = sum(p.numel() for p in model.parameters() if p.requires_grad)
    main_ = calcul_main(model.config, a.r)
    print(f"{len(adaptees)} matrices adaptées ; paramètres entraînables : code {entrainables:,} / "
          f"calcul à la main {main_['total']:,} ; base {total_base:,}", flush=True)
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=a.lr, weight_decay=0.0)
    pas_par_epoque = math.ceil(len(enc_train) / a.lot)
    total_pas = pas_par_epoque * a.epoques if a.etapes_max is None else min(a.etapes_max, pas_par_epoque * a.epoques)
    echauffement = max(1, total_pas // 10)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / echauffement if s < echauffement
        else max(0.0, (total_pas - s) / max(1, total_pas - echauffement)))

    pertes = [{"pas": 0, "epoque": 0.0, "perte_val": perte_val_avant}]
    print(f"pas 0 : perte val {perte_val_avant:.4f}", flush=True)
    model.train()
    pas, t0 = 0, time.perf_counter()
    fin = False
    for epoque in range(a.epoques):
        for ids, lab, att in lots(enc_train, a.lot, pad, True, rng):
            sortie = model(input_ids=ids, attention_mask=att, labels=lab)
            sortie.loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
            sched.step()
            opt.zero_grad(set_to_none=True)
            pas += 1
            ligne = {"pas": pas, "epoque": round(pas / pas_par_epoque, 3), "perte_train": sortie.loss.item(),
                     "lr": sched.get_last_lr()[0]}
            if pas % a.eval_chaque == 0 or pas == total_pas:
                ligne["perte_val"] = perte_validation(model, enc_val, a.lot, pad)
            pertes.append(ligne)
            print(f"pas {pas}/{total_pas} : perte train {ligne['perte_train']:.4f}"
                  + (f", val {ligne['perte_val']:.4f}" if "perte_val" in ligne else "")
                  + f" ({time.perf_counter() - t0:.0f} s)", flush=True)
            if pas >= total_pas:
                fin = True
                break
        if fin:
            break
    duree = time.perf_counter() - t0
    Path(ROOT / "sorties_lora").mkdir(exist_ok=True)
    torch.save({k: v for k, v in model.state_dict().items() if k.endswith((".A", ".B"))},
               ROOT / "sorties_lora/adaptateur_r{}.pt".format(a.r))

    # 3) après adaptation
    format_lignes += generer(model, tok, test, "smollm2-360m_lora", a.max_tokens)
    Path(a.sortie_format).write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in format_lignes), "utf-8")
    Path(a.sortie_pertes).write_text("".join(json.dumps(l) + "\n" for l in pertes), "utf-8")
    info = {
        "modele": MODEL, "revision": REV, "materiel": torch.cuda.get_device_name(0) if DEVICE == "cuda" else (platform.processor() or platform.machine()),
        "device": DEVICE,
        "torch": torch.__version__, "hyperparametres": {k: v for k, v in vars(a).items() if not k.startswith("sortie")},
        "matrices_adaptees": CIBLES, "nb_matrices": len(adaptees),
        "parametres_base": total_base, "parametres_entrainables_code": entrainables,
        "parametres_entrainables_main": main_, "part_entrainable": entrainables / total_base,
        "exemples": {"train": len(enc_train), "validation": len(enc_val), "test": len(test)},
        "pas": pas, "duree_entrainement_s": round(duree, 1),
        "perte_val_avant": perte_val_avant, "perte_val_apres": pertes[-1].get("perte_val"),
    }
    Path(a.sortie_info).write_text(json.dumps(info, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

import argparse
import csv
import hashlib
import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from urllib.parse import urlparse

import requests
from tqdm.auto import tqdm


CATEGORIES = [
    "LIEU_GENERIQUE", "FRANCE", "AMERIQUES", "AFRIQUE", "MOYEN_ORIENT",
    "ASIE", "EUROPE", "RUSSIE", "OCEANIE", "ESPACE_TRANSNATIONAL",
    "LIEU_CELESTE", "LIEU_IMAGINAIRE", "INDETERMINE",
]
TITRES = dict(zip(CATEGORIES, [
    "Lieux génériques", "France", "Amériques", "Afrique", "Moyen-Orient",
    "Asie", "Europe", "Russie", "Océanie", "Espaces transnationaux / planétaires",
    "Lieux célestes", "Lieux imaginaires", "Autres / indéterminés",
]))
COULEURS = dict(zip(CATEGORIES, [
    "#796100", "#DC143C", "#D66B00", "#2E754D", "#A65B00",
    "#70507D", "#276A9B", "#8C1D25", "#007D80", "#555555",
    "#4B519C", "#9B305C", "#777777",
]))
MODEL = "mistralai/Mistral-Small-3.1-24B-Instruct-2503"
ECHEC_TECHNIQUE = "ECHEC_TECHNIQUE"


def collecter_termes(annotations):
    termes = {}
    for chanson in annotations:
        if chanson["statut"] != "ok":
            continue
        if not isinstance(chanson.get("entities"), list):
            raise ValueError(f"Entités absentes : {chanson['doc_id']}")
        for entite in chanson["entities"]:
            mention = entite["mention"]
            if not isinstance(mention, str) or not mention.strip():
                raise ValueError(f"Mention brute invalide : {mention!r}")
            terme = termes.setdefault(mention, {
                "mention": mention, "occurrences": 0, "documents": set(),
                "labels": Counter(), "exemples": [],
            })
            terme["occurrences"] += 1
            terme["documents"].add(str(chanson["doc_id"]))
            terme["labels"][entite["label"]] += 1
            exemple = {
                "nom_normalise_indicatif": entite.get("normalized_place"),
                "label_automatique": entite["label"],
                "justification_automatique": entite.get("justification"),
                "titre": chanson.get("title"),
            }
            if exemple not in terme["exemples"] and len(terme["exemples"]) < 3:
                terme["exemples"].append(exemple)
    resultat = sorted(termes.values(), key=lambda t: (-t["occurrences"], t["mention"]))
    for indice, terme in enumerate(resultat):
        terme["id"] = indice
        terme["chansons"] = len(terme.pop("documents"))
        terme["labels"] = dict(terme["labels"])
    return resultat


def valider_reponse(objet, attendus):
    if not isinstance(objet, dict) or not isinstance(objet.get("classifications"), list):
        raise ValueError("Réponse sans liste de classifications.")
    lignes = objet["classifications"]
    ids = []
    for ligne in lignes:
        if not isinstance(ligne, dict) or type(ligne.get("id")) is not int:
            raise ValueError(f"Identifiant de classification invalide : {ligne!r}")
        if ligne.get("categorie") not in CATEGORIES:
            raise ValueError(f"Catégorie invalide : {ligne!r}")
        if not isinstance(ligne.get("justification"), str) or not ligne["justification"].strip():
            raise ValueError(f"Justification absente : {ligne!r}")
        ids.append(ligne["id"])
    if len(ids) != len(set(ids)) or set(ids) != set(attendus):
        raise ValueError(f"Couverture invalide : attendus {attendus}, reçus {ids}")
    par_id = {ligne["id"]: ligne for ligne in lignes}
    return [par_id[indice] for indice in attendus]


def classifier_lot(lot, consigne, endpoint, headers, model):
    schema = {
        "type": "object", "additionalProperties": False,
        "properties": {"classifications": {
            "type": "array", "minItems": len(lot), "maxItems": len(lot),
            "items": {
                "type": "object", "additionalProperties": False,
                "properties": {
                    "id": {"type": "integer", "enum": [t["id"] for t in lot]},
                    "categorie": {"type": "string", "enum": CATEGORIES},
                    "justification": {"type": "string", "minLength": 1},
                },
                "required": ["id", "categorie", "justification"],
            },
        }},
        "required": ["classifications"],
    }
    response = requests.post(
        f"{endpoint}/chat/completions", headers=headers, timeout=180,
        json={
            "model": model, "temperature": 0, "seed": 42, "max_tokens": 4096,
            "messages": [
                {"role": "system", "content": consigne},
                {"role": "user", "content": json.dumps(lot, ensure_ascii=False)},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "categories_lieux", "strict": True, "schema": schema},
            },
        },
    )
    response.raise_for_status()
    choix = response.json()["choices"][0]
    if choix["finish_reason"] == "length":
        if len(lot) > 1:
            milieu = len(lot) // 2
            tqdm.write(f"Réponse tronquée : nouveau traitement du lot de {len(lot)} termes en deux parties.")
            return (classifier_lot(lot[:milieu], consigne, endpoint, headers, model)
                    + classifier_lot(lot[milieu:], consigne, endpoint, headers, model))
        tqdm.write(f"Échec technique pour la mention {lot[0]['mention']!r} (id {lot[0]['id']}) : réponse tronquée.")
        return [{
            "id": lot[0]["id"], "categorie": ECHEC_TECHNIQUE,
            "justification": "Échec technique : réponse tronquée pour cette mention seule.",
            "erreur": "length",
        }]
    if choix["finish_reason"] != "stop":
        raise ValueError(f"Réponse interrompue : {choix['finish_reason']}")
    return valider_reponse(json.loads(choix["message"]["content"]), [t["id"] for t in lot])


def main():
    parser = argparse.ArgumentParser(description="Catégoriser les mentions brutes via vLLM local.")
    parser.add_argument("--run-label", default="pilot_file_continue_v3_5000_10to4000w")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8014/v1")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--batch-size", type=int, default=20)
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()
    if args.batch_size < 1 or args.concurrency < 1 or (args.limit is not None and args.limit < 1):
        parser.error("Les tailles et la concurrence doivent être positives.")
    url = urlparse(args.endpoint)
    if url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("Seul un endpoint HTTP local est autorisé.")
    root = Path(__file__).resolve().parent
    source = root / "data" / "results" / f"lieux_rap_{args.run_label}.json"
    consigne = (root / "consigne_categorisation_lieux.md").read_text(encoding="utf-8")
    consigne = consigne.split("## Utilisation", 1)[0]
    annotations_bytes = source.read_bytes()
    termes = collecter_termes(json.loads(annotations_bytes))
    selection = termes[:args.limit] if args.limit else termes
    key = os.environ.get("VLLM_API_KEY")
    key_path = Path.home() / ".vllm_key"
    if not key and key_path.is_file():
        key = key_path.read_text().strip()
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    response = requests.get(f"{args.endpoint}/models", headers=headers, timeout=15)
    response.raise_for_status()
    if args.model not in {m["id"] for m in response.json()["data"]}:
        raise ValueError(f"Modèle absent de l'endpoint : {args.model}")
    signature = hashlib.sha256(
        annotations_bytes + consigne.encode() + args.model.encode()
    ).hexdigest()
    portee = f"{args.run_label}_{'pilot' + str(args.limit) if args.limit else 'full'}"
    radical = f"lieux_rap_categorisation_{portee}"
    checkpoint = source.parent / f"{radical}_checkpoint.jsonl"
    resultats = {}
    if checkpoint.exists():
        for ligne in checkpoint.read_text(encoding="utf-8").splitlines():
            record = json.loads(ligne)
            if record["signature"] != signature:
                raise ValueError("Checkpoint incompatible avec le corpus, la consigne ou le modèle.")
            indice = record["id"]
            if indice in resultats or not 0 <= indice < len(selection):
                raise ValueError(f"Identifiant de checkpoint invalide ou dupliqué : {indice}")
            if "erreur" in record:
                if (record["erreur"] != "length" or record.get("categorie") != ECHEC_TECHNIQUE
                        or not isinstance(record.get("justification"), str)
                        or not record["justification"].strip()):
                    raise ValueError(f"Échec technique invalide dans le checkpoint : {record!r}")
            else:
                valider_reponse({"classifications": [record]}, [indice])
            resultats[indice] = record
    restants = [t for t in selection if t["id"] not in resultats]
    lots = [restants[i:i + args.batch_size] for i in range(0, len(restants), args.batch_size)]
    debut = perf_counter()
    with checkpoint.open("a", encoding="utf-8") as fichier:
        with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
            futures = {
                pool.submit(classifier_lot, lot, consigne, args.endpoint, headers, args.model):
                [t["id"] for t in lot]
                for lot in lots
            }
            with tqdm(total=len(selection), initial=len(resultats),
                      desc="Catégorisation des lieux", unit="termes") as progress:
                for future in as_completed(futures):
                    for record in future.result():
                        record["signature"] = signature
                        resultats[record["id"]] = record
                        fichier.write(json.dumps(record, ensure_ascii=False) + "\n")
                    fichier.flush()
                    progress.update(len(futures[future]))
    if set(resultats) != {t["id"] for t in selection}:
        raise ValueError("La classification finale n'est pas complète.")
    lignes = [
        {
            "mention": t["mention"], "categorie": resultats[t["id"]]["categorie"],
            "justification_categorie": resultats[t["id"]]["justification"],
            "occurrences": t["occurrences"], "chansons": t["chansons"],
            "labels_annotation": json.dumps(t["labels"], ensure_ascii=False),
            "modele_categorisation": args.model, "signature": signature,
            "statut_categorisation": "echec_reponse_tronquee" if "erreur" in resultats[t["id"]] else "ok",
        }
        for t in selection
    ]
    sortie = source.parent / f"{radical}.csv"
    with sortie.open("w", encoding="utf-8", newline="") as fichier:
        writer = csv.DictWriter(fichier, fieldnames=list(lignes[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(lignes)
    secondes = perf_counter() - debut
    performance = {
        "timestamp": datetime.now(timezone.utc).isoformat(), "step": "categorisation_lieux_rap",
        "run_label": portee, "requested_n": len(selection), "items_processed": len(restants),
        "items_failed": sum("erreur" in record for record in resultats.values()),
        "batch_size": args.batch_size, "concurrency": args.concurrency,
        "max_tokens": 4096, "model": args.model, "elapsed_seconds": round(secondes, 3),
        "items_per_second": len(restants) / secondes if secondes else 0,
    }
    perf_dir = root / "data" / "performance"
    perf_dir.mkdir(parents=True, exist_ok=True)
    for chemin in [perf_dir / f"{radical}_report.csv", perf_dir / "performance_runs.csv"]:
        historique = chemin.name == "performance_runs.csv"
        with chemin.open("a" if historique else "w", encoding="utf-8", newline="") as fichier:
            writer = csv.DictWriter(fichier, fieldnames=list(performance), lineterminator="\n")
            if not historique or fichier.tell() == 0:
                writer.writeheader()
            writer.writerow(performance)
    print(f"{len(lignes)} / {len(selection)} termes classifiés ; {secondes:.1f} s ; {sortie}")
    print(dict(Counter(ligne["categorie"] for ligne in lignes)))


if __name__ == "__main__":
    main()

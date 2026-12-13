import json
from collections import Counter
from pathlib import Path

import pandas as pd


BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
RUN = "full_file_continue_v3_84145_10to4000w"


def nombre(valeur):
    return f"{int(valeur):,}".replace(",", r"\,")


def decimal(valeur, chiffres=1):
    return f"{valeur:.{chiffres}f}".replace(".", ",")


def tex(texte):
    replacements = {
        "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$",
        "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}",
    }
    return "".join(replacements.get(c, c) for c in str(texte))


def tableau(nom, entetes, lignes, alignement):
    texte = (
        f"\\begin{{tabular}}{{{alignement}}}\n\\toprule\n"
        + " & ".join(entetes) + r" \\" + "\n\\midrule\n"
        + "\n".join(" & ".join(map(str, ligne)) + r" \\" for ligne in lignes)
        + "\n\\bottomrule\n\\end{tabular}\n"
    )
    (BASE / nom).write_text(texte, encoding="utf-8")


def main():
    import sys
    sys.path.insert(0, str(ROOT))
    from categorisation_lieux_rap_mistral import CATEGORIES, TITRES

    results = ROOT / "data/results"
    annotations = json.loads((results / f"lieux_rap_{RUN}.json").read_text(encoding="utf-8"))
    if len(annotations) != 84145:
        raise ValueError("La présentation exige le corpus complet de 84 145 chansons sélectionnées.")
    ok = [a for a in annotations if a["statut"] == "ok"]
    entites = [e for a in ok for e in a["entities"]]
    comptes = Counter(e["mention"] for e in entites)
    classifications = pd.read_csv(
        results / f"lieux_rap_categorisation_{RUN}_full.csv", keep_default_na=False,
    )
    if classifications["mention"].duplicated().any() or set(classifications["mention"]) != set(comptes):
        raise ValueError("La recatégorisation ne couvre pas exactement les formes du corpus.")
    if not classifications["categorie"].isin(CATEGORIES).all():
        raise ValueError("Catégorie analytique inconnue.")
    if any(int(r.occurrences) != comptes[r.mention] for r in classifications.itertuples()):
        raise ValueError("Les fréquences de la recatégorisation diffèrent de l'annotation.")
    carte = pd.read_csv(
        results / f"lieux_rap_carte_semantique_{RUN}_top200_min2chansons.csv",
        keep_default_na=False,
    )
    if len(carte) != 200:
        raise ValueError("La carte doit contenir 200 mentions.")
    lookup = classifications.set_index("mention")["categorie"]
    if any(r.categorie != lookup[r.lieu] for r in carte.itertuples()):
        raise ValueError("La carte n'utilise pas la nouvelle catégorisation.")
    labels = {}
    for e in entites:
        labels.setdefault(e["mention"], set()).add(e["label"])
    chevauchements = sum(len(c) > 1 for c in labels.values())
    periodes = pd.read_csv(results / f"lieux_rap_stats_periodes_{RUN}.csv")
    perf = ROOT / "data/performance"
    annotation_perf = pd.read_csv(perf / f"lieux_rap_{RUN}_report.csv").iloc[0]
    categorisation_perf = pd.read_csv(perf / f"lieux_rap_categorisation_{RUN}_full_report.csv").iloc[0]
    umap_perf = pd.read_csv(perf / f"lieux_rap_carte_semantique_{RUN}_top200_min2chansons_report.csv").iloc[0]
    if int(annotation_perf["requested_n"]) != len(annotations):
        raise ValueError("Rapport d'annotation incompatible avec le corpus.")
    avec = sum(bool(a["entities"]) for a in ok)
    macros = {
        "nPilote": nombre(len(annotations)), "nOk": nombre(len(ok)),
        "nEchecs": nombre(len(annotations) - len(ok)),
        "pctEchecs": decimal(100 * (len(annotations) - len(ok)) / len(annotations)),
        "nAvec": nombre(avec), "nSans": nombre(len(ok) - avec),
        "pctAvec": decimal(100 * avec / len(ok)),
        "nMentions": nombre(len(entites)), "nFormes": nombre(len(comptes)),
        "nChevauchements": nombre(chevauchements),
        "pctChevauchements": decimal(100 * chevauchements / len(comptes)),
        "nAdmissibles": nombre(classifications["chansons"].ge(2).sum()),
        "nSansPeriode": nombre(len(ok) - periodes["chansons_annotées"].sum()),
        "nMentionsSansPeriode": nombre(len(entites) - periodes["mentions_de_lieux"].sum()),
        "minutesAnnotation": decimal(annotation_perf["elapsed_seconds"] / 60),
        "minutesCategorisation": decimal(categorisation_perf["elapsed_seconds"] / 60),
        "nRepriseCategorisation": nombre(categorisation_perf["items_processed"]),
        "secondesUmap": decimal(umap_perf["elapsed_seconds"]),
        "debitAnnotation": decimal(annotation_perf["items_per_second"], 2),
        "debitCategorisation": decimal(categorisation_perf["items_per_second"], 2),
    }
    (BASE / "chiffres.tex").write_text(
        "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in macros.items()) + "\n",
        encoding="utf-8",
    )
    tableau(
        "tab_periodes.tex", ["Période", "Chansons", "Avec lieu (\\%)", "Mentions / chanson"],
        [(tex(r["periode"]), nombre(r["chansons_annotées"]),
          decimal(100 * r["chansons_avec_lieux"] / r["chansons_annotées"]),
          decimal(r["mentions_par_chanson"], 2)) for _, r in periodes.iterrows()],
        "lrrr",
    )
    summary = classifications.groupby("categorie").agg(
        formes=("mention", "size"), mentions=("occurrences", "sum"),
    ).reindex(CATEGORIES, fill_value=0)
    tableau(
        "tab_categories.tex", ["Catégorie analytique", "Formes", "Occurrences", "Part (\\%)"],
        [(tex(TITRES[c]), nombre(r["formes"]), nombre(r["mentions"]),
          decimal(100 * r["mentions"] / len(entites))) for c, r in summary.iterrows()],
        "lrrr",
    )
    tableau(
        "tab_top.tex", ["Mention brute", "Occurrences", "Chansons", "Catégorie"],
        [(tex(r.mention), nombre(r.occurrences), nombre(r.chansons), tex(TITRES[r.categorie]))
         for r in classifications.sort_values(["occurrences", "mention"], ascending=[False, True]).head(10).itertuples()],
        "lrrl",
    )
    titres_ner = {
        "CODE_DEPARTEMENT": "Code de département",
        "NOM_DEPARTEMENT": "Nom de département",
        "ALIAS_DEPARTEMENT": "Alias de département",
        "LIEU_REEL": "Lieu réel",
        "ARGOT_LIEU_REEL": "Argot de lieu réel",
        "LIEU_FICTIONNEL": "Lieu fictionnel",
        "ALIAS_LIEU_FICTIONNEL": "Alias de lieu fictionnel",
    }
    counts = Counter(e["label"] for e in entites)
    tableau(
        "tab_ner.tex", ["Filet de détection", "Occurrences"],
        [(tex(t), nombre(counts[c])) for c, t in titres_ner.items()], "lr",
    )
    for image in [
        f"lieux_rap_mentions_periodes_{RUN}.png",
        f"lieux_rap_couverture_periodes_{RUN}.png",
        f"lieux_rap_carte_semantique_{RUN}_top200_min2chansons.png",
    ]:
        if not (ROOT / "images" / image).is_file():
            raise FileNotFoundError(f"Figure du corpus complet absente : {image}")
    print(f"Synthèse vérifiée : {len(ok)} chansons ok, {len(entites)} mentions, {len(comptes)} formes.")


if __name__ == "__main__":
    main()

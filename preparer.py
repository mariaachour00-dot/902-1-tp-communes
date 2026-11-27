import json
import subprocess
from pathlib import Path

import geopandas as gpd
import pandas as pd

# ---------------------------------------------------------------- réglages
SEUIL_PART_PARC = 0.1     # % : une commune est retenue si au moins ce % de son territoire est dans
                          # le Parc (cœur ou aire).
SEUIL_COEUR = 0.01        
BORNES_PART_COEUR = [SEUIL_COEUR, 10, 30]   # % : bornes des classes de la part en cœur.
                                            
RAYON_MAX_PX = 28         # rayon, en pixels, du cercle de la commune la plus peuplée

GPKG_ENTREE = "donnees/communes_64_65.gpkg"
GPKG = Path("donnees/communes.gpkg")
PMTILES = Path("donnees/communes.pmtiles")
STATS = Path("donnees/stats.json")
CONTROLES = Path("controles.txt")

# chaque lancement repart de zéro
for fichier in (GPKG, PMTILES, STATS, CONTROLES):
    fichier.unlink(missing_ok=True)

journal = open(CONTROLES, "w", encoding="utf-8")


def p(*morceaux):
    """Affiche et garde la ligne dans controles.txt."""
    texte = " ".join(str(m) for m in morceaux)
    print(texte)
    journal.write(texte + "\n")


# ---------------------------------------------------------------- lecture
communes = gpd.read_file(GPKG_ENTREE, layer="communes")          # tracé généralisé
precis = gpd.read_file(GPKG_ENTREE, layer="communes_precis")     # tracé à pleine précision
coeur_ll = gpd.read_file("donnees/pnp_coeur.geojson")            # EPSG:4326
aire_ll = gpd.read_file("donnees/pnp_aire_adhesion.geojson")     # EPSG:4326

p("== Systèmes de coordonnées")
p("communes :", communes.crs, "| communes_precis :", precis.crs)
p("cœur :", coeur_ll.crs, "| aire :", aire_ll.crs)

# les surfaces se calculent en mètres : cœur et aire passent en Lambert-93
coeur = coeur_ll.to_crs(2154)
aire = aire_ll.to_crs(2154)

# chacun en une seule géométrie
coeur_u = coeur.dissolve().geometry.iloc[0]
aire_u = aire.dissolve().geometry.iloc[0]
parc_u = coeur_u.union(aire_u)

p("\n== Données")
p("communes :", len(communes), "| communes_precis :", len(precis))
p("surface du cœur (km²) :", round(coeur_u.area / 1e6, 1),
  "| aire d'adhésion (km²) :", round(aire_u.area / 1e6, 1),
  "| recouvrement cœur/aire (km²) :", round(coeur_u.intersection(aire_u).area / 1e6, 3))
p("dates de la population :", communes["date_population"].astype(str).unique())
p("populations manquantes :", int(communes["population"].isna().sum()))

# contrôle de la surface : surface_km2 (donnée) contre l'aire recalculée sur le tracé précis
ref = precis.assign(aire_km2=precis.geometry.area / 1e6).merge(
    communes[["code_insee", "surface_km2"]], on="code_insee")
ecart = ((ref["aire_km2"] - ref["surface_km2"]).abs() / ref["surface_km2"] * 100).max()
p("écart maximal surface_km2 / aire recalculée sur le tracé précis (%) :", round(ecart, 3))


# ---------------------------------------------------------------- parts de surface
def calculer_parts(couche):
    """Part (%) de la surface de chaque commune dans le cœur, l'aire, le Parc (cœur ou aire)."""
    s = couche.geometry
    surface = s.area
    out = pd.DataFrame({"code_insee": couche["code_insee"].values})
    out["part_coeur"] = (s.intersection(coeur_u).area / surface * 100).values
    out["part_aire"] = (s.intersection(aire_u).area / surface * 100).values
    out["part_parc"] = (s.intersection(parc_u).area / surface * 100).values
    return out


parts_precis = calculer_parts(precis)
parts_general = calculer_parts(communes)

p("\n== Sélection des communes : part du territoire dans le Parc (cœur ou aire)")
p("communes qui touchent le Parc (part_parc > 0), tracé précis :", int((parts_precis["part_parc"] > 0).sum()),
  "| tracé généralisé :", int((parts_general["part_parc"] > 0).sum()))
petites = parts_precis[parts_precis["part_parc"] > 0].merge(
    precis[["code_insee", "nom"]], on="code_insee").sort_values("part_parc")
p("\nLes 50 plus petites parts non nulles (tracé précis), pour choisir le seuil :")
p(petites[["nom", "part_parc", "part_coeur", "part_aire"]].head(50).round(4).to_string(index=False))
p("\nLes 10 suivantes :")
p(petites[["nom", "part_parc"]].iloc[50:60].round(4).to_string(index=False))

retenues_precis = set(parts_precis.loc[parts_precis["part_parc"] >= SEUIL_PART_PARC, "code_insee"])
retenues_general = set(parts_general.loc[parts_general["part_parc"] >= SEUIL_PART_PARC, "code_insee"])
p(f"\nSeuil retenu : {SEUIL_PART_PARC} %")
p("communes retenues, tracé précis :", len(retenues_precis),
  "| tracé généralisé :", len(retenues_general),
  "| différence :", sorted(retenues_precis ^ retenues_general))

# la sélection se fait sur le tracé précis ; la carte dessine le tracé généralisé
sel = communes[communes["code_insee"].isin(retenues_precis)] \
    .merge(parts_precis, on="code_insee", how="left")
sel = sel.rename(columns={"part_coeur": "part_coeur_pct", "part_aire": "part_aire_pct",
                          "part_parc": "part_parc_pct"})
for colonne in ("part_coeur_pct", "part_aire_pct", "part_parc_pct"):
    sel[colonne] = sel[colonne].round(2)
sel["date_population"] = sel["date_population"].astype(str)
# statut : une part en cœur sous le seuil est comptée comme nulle
sel["statut"] = ["avec_coeur" if v >= SEUIL_COEUR else "aire_seule" for v in sel["part_coeur_pct"]]

p("\n== Communes retenues")
p("nombre :", len(sel), "| par département :", sel["departement"].value_counts().to_dict())
p("population totale de ces communes :", int(sel["population"].sum()),
  "(population des communes entières, pas celle vivant dans le Parc)")
p("statut :", sel["statut"].value_counts().to_dict())

# distribution de la part en cœur
p("\nDistribution de la part du territoire en cœur, classes actuelles :")
valeurs = sel["part_coeur_pct"]
bas = [None] + BORNES_PART_COEUR
haut = BORNES_PART_COEUR + [None]
for b, h in zip(bas, haut):
    masque = pd.Series(True, index=sel.index)
    if b is not None:
        masque = masque & (valeurs >= b)
    if h is not None:
        masque = masque & (valeurs < h)
    p(f"  de {b} à {h} % :", int(masque.sum()), "communes")
p("\nCommunes avec du cœur, de la plus petite part à la plus grande :")
avec = sel[sel["statut"] == "avec_coeur"].sort_values("part_coeur_pct")
p(avec[["nom", "part_coeur_pct"]].to_string(index=False))

# ---------------------------------------------------------------- cercles et points
pop_max = float(sel["population"].max())
sel["rayon_px"] = (RAYON_MAX_PX * (sel["population"] / pop_max) ** 0.5).round(1)  # aire du cercle population

colonnes = ["code_insee", "nom", "departement", "population", "date_population", "surface_km2",
            "part_coeur_pct", "part_aire_pct", "part_parc_pct", "statut", "rayon_px"]
polygones = sel[colonnes + ["geometry"]]

points = polygones.copy()
points["geometry"] = polygones.geometry.representative_point()   # un point garanti dans le polygone
points = points.sort_values("population", ascending=False)       # les grands cercles d'abord
dedans = points.geometry.within(polygones.geometry)              # alignés par index
p("\npoints situés dans leur commune :", int(dedans.sum()), "sur", len(points))
centres = polygones.geometry.centroid
p("(pour comparaison, centroïdes dans leur commune :", int(centres.within(polygones.geometry).sum()), "sur", len(polygones), ")")

# ---------------------------------------------------------------- GeoPackage puis PMTiles
polygones.to_crs(4326).to_file(GPKG, layer="communes")
points.to_crs(4326).to_file(GPKG, layer="points")
coeur_ll[["nom", "geometry"]].to_file(GPKG, layer="coeur")
aire_ll[["nom", "geometry"]].to_file(GPKG, layer="aire")

subprocess.run([
    "ogr2ogr", "-f", "PMTiles",
    str(PMTILES), str(GPKG),
    "-dsco", "MINZOOM=6", "-dsco", "MAXZOOM=14",
    "-preserve_fid",
], check=True)
p("\nPMTiles :", PMTILES, "|", PMTILES.stat().st_size, "octets")

# ce que le tuilage a gardé, zoom par zoom 
lignes = []
for zoom in range(6, 15):
    c = gpd.read_file(PMTILES, layer="communes", ZOOM_LEVEL=zoom)
    pt = gpd.read_file(PMTILES, layer="points", ZOOM_LEVEL=zoom)
    lignes.append({"zoom": zoom, "communes": c["code_insee"].nunique(),
                   "points": pt["code_insee"].nunique(), "donnee": len(sel)})
p("\nCommunes et points présents dans les tuiles, par zoom :")
p(pd.DataFrame(lignes).to_string(index=False))

# ---------------------------------------------------------------- ce que lit la carte
STATS.write_text(json.dumps({
    "pop_max": pop_max,
    "rayon_max_px": RAYON_MAX_PX,
    "bornes_part_coeur": BORNES_PART_COEUR,
    "echantillons_population": [500, 2000, 7000],
}, ensure_ascii=False, indent=2), encoding="utf-8")
p("\nstats.json écrit :", STATS)
journal.close()

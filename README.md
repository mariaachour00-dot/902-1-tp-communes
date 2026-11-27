# Portrait des communes du Parc national des Pyrénées

Carte en ligne : <ADRESSE GITHUB PAGES>

## Fichiers

- `index.html` : la carte
- `donnees/communes.pmtiles` : les couches lues par la carte (communes, points, cœur, aire d'adhésion)
- `donnees/stats.json` : bornes des classes et taille des cercles, écrits par le script, lus par la carte
- `preparer.py` : le script qui produit les deux fichiers ci-dessus
- `controles.txt` : les chiffres des contrôles, écrits par le script


## Choix

**Communes retenues.** Une commune est retenue si au moins 0,1 % de son territoire est dans le Parc (cœur ou aire d'adhésion). Les parts de surface sont calculées en Lambert-93 (EPSG:2154) sur le tracé précis (`communes_precis`) ; la carte dessine le tracé généralisé (`communes`). Les valeurs s'écartent sur les plus petites parts : avec le même seuil, 105 communes sont retenues sur le tracé généralisé contre 69 sur le tracé précis, où 38 communes ne sont que des liserés (au plus 0,0094 %). Résultat : 69 communes.

**Habitants (un effectif).** Un cercle par commune, de surface proportionnelle à la population municipale (INSEE) : le rayon varie comme la racine carrée de la population. Le cercle est posé sur un point situé dans la commune.

**Part du territoire en cœur (un taux).** Des classes de couleur, du clair au foncé. Bornes : 10 et 30 %, choisies d'après la distribution (55 communes à zéro, 2 communes entre 0,01 et 10 %, 5 entre 10 et 30 %, 7 à 30 % et plus). Une part en cœur inférieure à 0,01 % est comptée comme nulle : les 55 communes concernées sont à 0,0000 % dans le tableau, et la plus petite part en cœur est 2,36 % (Betpouey). Les communes sans cœur forment la première classe.

**Lecture.** Fiche au clic ; nom et aplat plus opaque au survol ; liste pour n'afficher que les communes avec du cœur ou en aire d'adhésion seule ; fond Plan IGN ou photographies aériennes ; ombrage léger du relief, décoché à l'ouverture pour ne pas gêner la lecture des aplats. Les aplats passent sous les écritures du Plan IGN.

## Contrôles

Chiffres relevés par `preparer.py` (voir `controles.txt`) :

- Systèmes de coordonnées : communes en EPSG:2154 ; cœur et aire en EPSG:4326, reprojetés en EPSG:2154 avant tout calcul de surface.
- Surface : écart maximal entre `surface_km2` et l'aire recalculée sur le tracé précis : 1,114 %.
- Communes qui touchent le Parc : 107 sur le tracé précis, 112 sur le tracé généralisé ; retenues : 69 et 105 ; différence : 36 communes.
- Recouvrement entre le cœur et l'aire d'adhésion : 0,014 km².
- Points dans leur commune : 69 sur 69 (centroïdes : 66 sur 69).
- Populations manquantes : 0 ; date(s) de la population : 2022-01-01.
- Tuiles : communes et points présents à chaque zoom de 6 à 14, contre 69 dans la donnée : 69 communes et 69 points à chaque zoom.
- Répartition : 14 communes avec du cœur, 55 en aire d'adhésion seule.
- Console du navigateur : un avertissement MapLibre (65 535 sommets par segment) à l'ouverture, sans effet visible.

## Limites

- La population affichée est celle de la **commune entière**, pas celle des habitants vivant dans le Parc : la carte ne répond pas à « combien d'habitants vivent dans le Parc ». Le total des communes retenues (31 164) le surestime. Une carte qui y répondrait demanderait la population des habitants vivant dans le Parc, et non celle des communes entières.
- La part en cœur est une part de **surface** : elle ne dit pas où vivent les habitants dans la commune.
- Le seuil de sélection (0,1 %) est un choix : une autre valeur change la liste (sous 0,0094 %, les 38 liserés entreraient ; aucune commune n'a une part entre 0,0094 % et 11,81 %).
- Les communes du fichier sont celles des Pyrénées-Atlantiques et des Hautes-Pyrénées.
- Le tracé affiché est généralisé : les parts sont calculées sur le tracé précis, le dessin est simplifié.
- Le cercle est posé en un point de la commune, qui n'est pas son centre de population.
- Bagnères-de-Bigorre, la commune la plus peuplée (7 060 habitants, le plus grand cercle), n'a pas de cœur et seulement 31,16 % de son territoire dans le Parc ; 55 communes sur 69 sont en aire d'adhésion seule.

## Sources et mentions de crédit

Communes : IGN, ADMIN EXPRESS, édition 2026 ; population : INSEE, population municipale. Cœur et aire d'adhésion : DREAL Nouvelle-Aquitaine. Fond : Plan IGN © IGN ; photographies aériennes © IGN ; relief © Mapterhorn. Licence Ouverte 2.0 (Etalab).

## Journal de bord

Erreurs et avertissements rencontrés

1. Favicon manquant : le navigateur renvoie une erreur 404 (Not Found) lors de la recherche du fichier favicon.ico. Cette erreur est sans conséquence sur l'affichage et le fonctionnement de la carte.

2. Script d'extension du navigateur : le message [Click & Read] Content script loaded apparaît dans la console. Il provient d'une extension du navigateur et non du code de la carte.

3. Avertissement MapLibre : un avertissement concernant la limite de 65 535 sommets par segment apparaît à l'ouverture de la carte. Il n'a pas d'effet visible sur son fonctionnement.

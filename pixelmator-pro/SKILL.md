---
name: pixelmator-pro
description: Guide for using the Pixelmator Pro MCP to create and edit images, thumbnails, compositions, and graphics. Use this skill whenever the user asks to create an image, edit a photo, make a thumbnail, design graphics, add text to images, remove backgrounds, apply effects, or do any visual editing work with Pixelmator Pro. Also use when the user mentions Pixelmator, image composition, photo retouching, visual design, or any task involving image manipulation — even if they don't explicitly mention Pixelmator.
---

# Pixelmator Pro — MCP Usage Guide

Guide pour utiliser le MCP Pixelmator Pro efficacement. Le MCP pilote Pixelmator Pro Creator Studio via AppleScript — chaque outil = une commande AppleScript séquentielle, pas de preview visuel pendant l'exécution.

## Concepts clés

### Stack de layers
Les layers fonctionnent comme une pile de calques transparents :
- Les layers du **haut** couvrent ceux du bas
- `add_text_layer` crée en **HAUT** du stack (devant tout)
- `add_image_layer` et les shapes (`make_rectangle`, `make_rounded_rectangle`) créent en **BAS** du stack (derrière tout)
- Construire bottom-up : fond d'abord, overlays ensuite, texte en dernier

### Noms des layers
Chaque layer reçoit un nom auto-généré ("Text", "Text 2", "Rectangle", "Image"). Le nom exact est nécessaire pour toute manipulation ultérieure :
- Chaque outil de création retourne le nom → le noter
- `list_layers` pour vérifier l'état courant
- `set_layer_properties` avec `new_name` pour renommer et s'y retrouver

### Coordonnées
- Origine `{0, 0}` = coin haut-gauche du canvas
- X augmente vers la droite, Y vers le bas
- Tout en pixels

## Workflow standard

### 1. Démarrer
```
create_document(width, height)    → canvas vierge
open_image(path)                  → éditer un fichier existant
```
Toujours commencer par `get_document_info` pour connaître les dimensions et le nombre de layers.

### 2. Construire (bottom-up)
Ajouter les éléments de fond en premier, ceux de devant en dernier :
1. Image de fond ou rectangle de couleur
2. Overlays, shapes, badges
3. Texte (ajouté en dernier = au-dessus de tout)

### 3. Styliser
Pour chaque layer :
- `set_shadow` → ombres portées (lisibilité du texte)
- `set_stroke` → contours (seulement "inside" ou "center")
- `color_adjustments` → luminosité, contraste, saturation...
- `set_blend_mode` → multiply, overlay, screen...
- `vignette` → assombrir les bords (focaliser l'attention)

### 4. Exporter
```
export(path, format, quality)
```
PNG pour la transparence, JPEG pour les photos/miniatures.

## Limitations critiques

### Ne fonctionne PAS
| Fonctionnalité | Problème |
|---|---|
| `visible` toggle | `set_layer_properties(visible=false)` ne marche pas |
| Stroke "outside" | Seulement "inside" et "center" disponibles |
| `remove_background` | Agit sur TOUT le document, pas un layer spécifique |
| Rotation | Aucun outil de rotation de layer |
| Undo | Pas d'undo — supprimer et recréer |
| Alignement texte | Pas de left/center/right |
| Réordonnancement | Impossible de déplacer un layer dans le stack après création |

### Étapes supplémentaires requises
- **Effets sur texte/shapes** : appeler `convert_to_pixels` (rasteriser) AVANT d'appliquer un blur. C'est destructif — le texte n'est plus éditable après.
- **Centrer du texte** : la position = coin haut-gauche de la bounding box. Formule approximative pour centrer horizontalement : `x = (largeur_canvas - (nb_caractères * taille_police * 0.6)) / 2`

## Patterns courants

### Miniature YouTube (1280x720)
1. `create_document(1280, 720)`
2. `add_image_layer(image_fond)` → noter le nom retourné
3. `set_layer_properties(fond, width=1280, height=720, x=0, y=0)` → ajuster à la taille
4. `color_adjustments(fond, brightness=-30)` → assombrir pour contraste texte
5. `add_text_layer("TITRE", font="Impact", size=120, color={r:255,g:255,b:255})`
6. `set_layer_properties(titre, x=calculé, y=250)`
7. `set_stroke(titre, color={r:0,g:0,b:0}, width=8, position="center")`
8. `set_shadow(titre, blur=15, distance=5, opacity=80)`
9. `export("/chemin/miniature.jpg", "JPEG", 95)`

### Texte style MrBeast (gros, contouré)
1. `add_text_layer(texte, font="Impact", size=100+, color=vif)`
2. `set_stroke(layer, color=noir/foncé, width=6-10, position="center")`
3. `set_shadow(layer, blur=10, distance=3, opacity=75)`

### Retouche photo
1. `open_image(chemin)`
2. `auto_enhance(type="color_balance")`
3. `color_adjustments(layer, contrast=15, vibrance=20, saturation=10)`
4. `sharpen(layer, amount=40, radius=1)`
5. `export(chemin, format)`

### Suppression fond + nouveau fond
1. `open_image(chemin_avec_sujet)`
2. `remove_background` → supprime le fond de tout le document
3. `make_rectangle(largeur, hauteur, couleur_nouveau_fond)` → va en bas du stack
4. `export(chemin)`

## Références rapides

### Tailles texte pour miniatures 1280x720
| Usage | Taille |
|---|---|
| Titre principal | 90-140pt (Impact, Helvetica Bold) |
| Sous-titre | 48-72pt |
| Badge/label | 36-48pt |
| Petit texte | 24-36pt (à éviter — illisible en miniature) |

### Combos couleurs haute visibilité
- Texte blanc + stroke noir → fonctionne sur tout
- Texte jaune `{r:255, g:215, b:0}` + stroke noir
- Texte rouge `{r:255, g:0, b:0}` + stroke blanc sur fond sombre

### Couleurs fréquentes
| Couleur | RGB |
|---|---|
| Blanc | `{r:255, g:255, b:255}` |
| Noir | `{r:0, g:0, b:0}` |
| Rouge | `{r:255, g:0, b:0}` |
| Jaune | `{r:255, g:215, b:0}` |
| Bleu | `{r:0, g:122, b:255}` |
| Vert | `{r:0, g:200, b:83}` |

## Bonnes pratiques MCP

- Toujours `list_layers` après des opérations complexes pour vérifier l'état
- Toujours exporter + vérifier visuellement (Read sur le PNG) après chaque étape majeure
- Grouper les layers liés avec `make_group` pour garder le panneau propre
- JPEG quality 90-95 pour les miniatures (bon ratio taille/qualité)
- Renommer les layers importants dès leur création pour éviter la confusion "Text" / "Text 2" / "Text 3"
- Fermer les documents temporaires par nom via AppleScript (`close document "nom" saving no`) pour éviter de fermer le mauvais document

## Bonnes pratiques design

Pour les règles de design de miniatures YouTube (composition, texte, couleurs, split-screen, etc.), lire `references/thumbnail-best-practices.md`. Ce fichier contient les principes issus de l'analyse de miniatures à haut CTR : règle des 3-5 mots, technique Blur & Pop, structure de layers pour l'effet "titre derrière les personnages", checklist avant export, et styles par niche (tech/IA, divertissement, tutos).

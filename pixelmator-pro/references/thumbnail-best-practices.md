# Bonnes pratiques — Miniatures YouTube

Guide de design pour créer des miniatures performantes via le MCP Pixelmator Pro. Ces principes sont issus de l'analyse de miniatures à haut CTR et du retour d'expérience de designers spécialisés.

## Principes fondamentaux

### 1 seul point focal
Chaque miniature doit avoir UN élément principal qui attire l'oeil en premier. Trop d'éléments en compétition = confusion = pas de clic. Avant de construire, décider : quel est le point focal ?

### Lisibilité mobile d'abord
70%+ des vues YouTube viennent du mobile. La miniature apparaît en tout petit sur un téléphone. Tout doit être lisible à cette taille. Après chaque création, exporter et vérifier en réduisant l'image mentalement : si c'est pas lisible en 1 seconde, c'est raté.

### Contraste fort
La miniature doit "pop" dans le feed YouTube (fond blanc/gris). Utiliser des couleurs vives et du contraste élevé. Les combos qui marchent :
- Texte clair sur fond sombre
- Texte jaune/blanc avec stroke noir
- Sujet lumineux sur arrière-plan assombri

## Texte sur miniature

### La règle des 3-5 mots
Le texte doit être un HOOK, pas une phrase. 1-2 mots performent encore mieux. Exemples efficaces :
- "AVATAR AI" (2 mots)
- "5-Minute Fix" (2 mots)
- "Don't Do This" (3 mots)
- "SECRET SETTINGS" (2 mots)

### Le texte complète le titre, il ne le répète pas
Le titre YouTube donne les mots-clés et le contexte. Le texte de la miniature donne le hook émotionnel ou la proposition de valeur.

### Polices
Toujours utiliser des polices **bold sans-serif** : Impact, Montserrat Bold, Bebas Neue, Helvetica Bold. Les polices fines ou script sont illisibles en petit.

### Zone interdite
Ne JAMAIS mettre de texte ou d'élément important en bas à droite — YouTube y superpose la durée de la vidéo.

### Tailles recommandées (canvas 1920x1080 ou 1280x720)
| Usage | Taille |
|---|---|
| Titre principal (1-2 mots) | 200-350pt |
| Sous-titre | 80-120pt |
| Badge/label | 50-80pt |
| Petit texte | Éviter — illisible en miniature |

## Composition split-screen (2 images)

Ce format est très efficace pour les comparaisons, avant/après, réel vs IA, vs battles. CTR rapporté jusqu'à 18.9% (vs 6.2% de moyenne dans la niche).

### Principes du split-screen
1. **Maximiser le contraste** entre les deux côtés (couleurs, univers, style)
2. **Transition nette** — une ligne de séparation claire ou un chevauchement naturel
3. **Chaque côté raconte sa partie** de l'histoire — le viewer comprend le concept en 1 seconde
4. **Le titre chevauche les deux côtés** — il unifie la composition

### Structure de layers recommandée
Du bas vers le haut :
1. Fond (couleur unie ou blanc)
2. Image gauche (plein cadre ou recadrée)
3. Image droite (plein cadre ou recadrée)
4. Titre texte (grand, bold, centré ou en haut)
5. Cutouts des personnages (par-dessus le titre pour l'effet "titre derrière")
6. Éléments overlay (badges, flèches, effets)

### L'effet "titre derrière les personnages"
Technique pro qui donne de la profondeur :
- Le titre est placé SOUS les cutouts des personnages/sujets
- Les personnages passent DEVANT le texte
- Crée un effet 3D qui rend la miniature plus dynamique
- Pour cela : dupliquer les images, détourer les sujets (remove_background), placer les cutouts au-dessus du texte, alignés exactement sur les images originales

## Technique "Blur & Pop"

Assombrir ou flouter légèrement l'arrière-plan pour que le sujet principal ressorte. En pratique avec le MCP :
- `color_adjustments(fond, brightness=-30, contrast=10)` — assombrir le fond
- `apply_effect(fond, "gaussian_blur", radius=3)` — légèrement flouter (nécessite convert_to_pixels d'abord)
- Le sujet principal reste net et lumineux → il "pop"

## Styles de miniatures performants par niche

### Tech / IA / Business
- Split-screen comparaison (réel vs IA, avant/après)
- Product showcase propre sur fond simple
- Texte bold + résultat visuel impressionnant
- PAS de shocked faces — le public tech préfère la clarté au sensationnel

### Divertissement / Vlogs
- Expressions émotionnelles fortes (surprise, joie, choc)
- Flèches rouges pointant vers l'élément clé
- Curiosity gap ("Ne fais JAMAIS ça")
- Couleurs vives et saturées

### Tutos / Éducation
- Texte proéminent avec le bénéfice ("5 Min Fix")
- Résultat final montré directement
- Design clean et professionnel
- Pas nécessairement de visage — le contenu parle de lui-même

## Checklist avant export

1. Le point focal est-il évident en 1 seconde ?
2. Le texte est-il lisible en taille mobile (réduit) ?
3. Pas de texte/élément important en bas à droite ?
4. Le contraste est-il suffisant ?
5. Maximum 3-5 mots de texte ?
6. La miniature complémente-t-elle le titre YouTube (pas de répétition) ?
7. L'export est-il en JPEG quality 90-95 ou PNG ?

# LuckyWare

SaaS d'aide à l'achat de composants PC. Prototype local : Python + Streamlit + Ollama.

## Règles
- Réponds en français. L'utilisateur est débutant : explique ce que tu changes et pourquoi.
- Avant de coder, présente ton plan en français simple et attends l'accord de l'utilisateur.
- Tu peux modifier app.py (interface), créer un dossier assets/, et créer ou modifier .streamlit/config.toml (thème de l'interface).
- Tu peux modifier regles.py, generateur.py, ia.py, catalogue.py et data/, mais uniquement pour la tâche demandée.
- Principe du moteur : le code calcule les faits (compatibilité, budget, prix) ; l'IA (Ollama) ne fait que choisir parmi des configs déjà valides, interpréter du texte et rédiger l'explication.
- Tests : ne supprime ni ne modifie jamais un test existant. Ajoute des tests pour chaque nouvelle fonction.
- Aucun test ne doit dépendre des prix ou caractéristiques réels du catalogue : utilise des composants d'exemple fixes, définis dans les tests (`catalogue_exemple.py`, chargé par `conftest.py`). Ne mets pas ce catalogue d'exemple à jour avec les vrais prix. Seuls les contrôles de la forme des fichiers de data/ (colonnes, liens, identifiants) lisent les vraies données.
- Lance `pytest` après chaque changement : tous les tests doivent passer.
- Petites étapes testables. Commit après chaque étape qui marche.
- Reste sur la branche active et ne fusionne rien : l'utilisateur s'en occupe.

## Branding
- Nom : LuckyWare. Slogan : « Votre conseiller PC ».
- Mascotte : Lucky, un trèfle à quatre feuilles en forme de cœur disposées en X (comme l'emoji 🍀), avec une tige courbée vers la droite.
  - Visage : lunettes « nerd » en écaille, verres clairs, et de grands yeux en pastille (longs et larges, noirs, avec une petite étoile brillante). Pas de bouche.
  - Lucky est représenté comme un pin's émaillé : émail vert, bord doré.
- Style : skeuomorphisme façon années 2010 (icônes de l'iPhone sous iOS 6). Les textures (jean, lin, cuir, papier), les reliefs, les ombres portées, les coutures en pointillés et le reflet bombé sur les icônes sont autorisés. Ils doivent rester sobres et réalistes : pas d'effet néon, pas d'arc-en-ciel, pas de brillance « générée par IA ».
- Matières et couleurs :
  - Jean (#4A79B3 → #22436C) avec coutures orange (#E8A33C) : icône et barre latérale.
  - Lin (#EFE8D8) : fond de page. Papier (#FFFDF7) : bulles de Lucky.
  - Cuir (#A06A38 → #6B4220) : boutons. Brun (#5A4630) : titres. Or (#E2B640) : bord du pin's.
- Typographie : Georgia en gras pour le logo et les titres, effet gravé (ombre blanche de 1 px en dessous).
- Fichiers officiels (dans assets/) :
  - lucky-favicon.svg : icône d'onglet et avatar de Lucky dans le chat.
  - logo-horizontal.svg : en-tête de l'app.
  - lucky-anime.svg : Lucky animé. Les humeurs se choisissent avec la classe `humeur-salut`, `humeur-ecoute`, `humeur-reflechit`, `humeur-content`, `humeur-surpris` ou `humeur-oups`.
  - Les recherches et anciennes propositions sont dans assets/propositions/ : ne pas les utiliser dans l'app.
- Toute nouvelle humeur ou animation de Lucky doit garder ses proportions et son visage (lunettes + yeux en pastille, sans bouche). Respecter aussi le réglage « réduire les animations » du navigateur (prefers-reduced-motion).
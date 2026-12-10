# CLAUDE.md

## Contexte

Outil Python d'analyse d'historiques de mains Winamax (voir `docs/SPEC.md`, qui fait foi pour le fonctionnel).
L'utilisateur est développeur PHP et **débutant en Python** : il ne code pas ce projet lui-même mais doit pouvoir **lire, comprendre et modifier** tout le code.

## Règle principale : du Python simple, lisible par un débutant

Écris le code comme le ferait un débutant appliqué en Python. La clarté passe avant la concision et l'élégance.

### À faire
- Des boucles `for` explicites, des `if / elif / else` simples.
- Des fonctions courtes, qui font une seule chose, avec un nom qui dit ce qu'elles font.
- Des noms de variables complets et explicites (`button_stack_in_bb`, pas `bs` ni `x`).
- Des variables intermédiaires pour nommer les étapes d'un calcul.
- Des classes simples avec un `__init__` écrit à la main.
- Une docstring en français pour chaque fonction et chaque classe : ce qu'elle reçoit, ce qu'elle renvoie, un exemple si utile.
- Des commentaires en français pour expliquer le **pourquoi**, surtout pour la logique poker (positions, all-in, tapis en BB).
- Pour chaque expression régulière : une constante nommée, un commentaire qui l'explique morceau par morceau et un exemple de ligne reconnue.
- Préférer les méthodes de chaîne simples (`startswith`, `split`, `strip`, `in`) quand elles suffisent ; utiliser une regex seulement quand c'est vraiment plus simple.

### À éviter
- Les list / dict / set comprehensions imbriquées ou avec condition complexe (une comprehension simple d'une ligne est tolérée si elle reste évidente ; dans le doute, une boucle).
- `lambda`, `map`, `filter`, `reduce`.
- Les décorateurs (dont `@dataclass`, `@property`, `@staticmethod`), sauf ceux imposés par Streamlit.
- Les générateurs et `yield`, `itertools`, `functools`, `collections` avancés.
- L'opérateur morse `:=`, les ternaires imbriqués, le `match / case`.
- L'héritage, les classes abstraites, les métaclasses.
- Les annotations de type complexes (`Optional[Dict[str, List[...]]]`) : des annotations simples (`str`, `int`, `list`) sont acceptées.
- Les astuces « pythoniques » peu connues (`zip(*...)`, unpacking avancé, slicing astucieux, `or` pour les valeurs par défaut).

## Conventions

- Python 3.11 ou plus.
- Noms de code (variables, fonctions, classes) en anglais ; commentaires, docstrings et documentation en français.
- Dépendances limitées à `streamlit`, `pandas`, `matplotlib`, `pytest`. Demander avant d'en ajouter une.
- Tests avec `pytest`, en `assert` simples, un test = un cas clairement nommé.

## Données personnelles

- Le dossier `data/` contient les vrais historiques de l'utilisateur, avec les pseudos des joueurs. Tu peux le **lire** pour développer et tester en local, mais jamais le commiter ni copier son contenu tel quel ailleurs dans le dépôt.
- Toute main ajoutée dans `tests/fixtures/` passe d'abord par `anonymize.py`. Vérifie qu'aucun pseudo réel ne reste avant de commiter.
- Aucun pseudo réel dans le code, les tests, la documentation, les messages de commit ou les PR.

## Git : règles obligatoires

- Chaque feature (une issue = une feature) démarre d'une branche `dev` **propre et à jour** :
  `git checkout dev`, `git pull`, vérifier avec `git status` qu'il n'y a aucune modification en cours, puis créer la branche de feature.
- Nommage des branches : `feature/<numero-issue>-<description-courte>`, ex. `feature/2-parseur-winamax`.
- **Interdit de pousser directement sur `main` ou sur `dev`.** Tout passe par une branche de feature et une pull request vers `dev`.
- **Interdit de fusionner soi-même une pull request**, même si les tests passent. La fusion est faite uniquement par l'utilisateur après relecture.
- Interdit de faire un `git push --force` sur `main` ou `dev`, et de réécrire l'historique de ces branches.
- La description de la PR rappelle l'issue concernée (`Closes #<numero>`), résume ce qui a été fait et indique comment tester.

## Façon de travailler

- Travailler issue par issue, dans l'ordre de `docs/SPEC.md` (section 7).
- Une issue n'est terminée que si ses tests passent **et** que la documentation (`README.md`, `docs/GUIDE_LECTURE.md`) est à jour pour ce qu'elle ajoute.
- Si le format réel des fichiers Winamax contredit `docs/SPEC.md`, suivre le fichier réel et le signaler en mettant à jour la spec.
- En cas d'ambiguïté sur une règle poker, poser la question plutôt que deviner.
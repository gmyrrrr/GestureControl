# Gesture Studio

Contrôle du Mac par webcam, dessin à deux mains et manipulation d’un cube 3D.
Le suivi des mains est local. L’application démarre en mode dessin.

**[Guide des gestes et des touches](docs/gestes.md)** · **[Réglages](config/gestures.json)** · **[Point d’entrée](gesture_control.py)**

## Lancer sur macOS

Depuis le dossier du projet, si l’environnement est déjà installé, lance simplement

```sh
.venv/bin/python gesture_control.py
```

Pour une première installation, utilise Python avec Tk et exécute ces commandes avant le lancement.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Le premier démarrage télécharge le modèle MediaPipe. Autorise la caméra dans les réglages de confidentialité de macOS. Pour la souris et les raccourcis, autorise aussi le lanceur Python dans **Accessibilité**.

## Par où commencer dans le code ?

Pour comprendre un clic, suis le parcours de la main droite.

1. [gesture_control.py](gesture_control.py) appelle [main()](src/app.py), qui crée la fenêtre et lance le suivi en arrière-plan.
2. [capture.py](src/capture.py) lit une image. [hand_tracking.py](src/hand_tracking.py) repère les mains et fournit les fonctions de reconnaissance des doigts.
3. [controller.py](src/controller.py) attribue les rôles gauche et droite, identifie les gestes et transmet une observation `Frame` au mode actif.
4. [mouse.py](src/intents/mouse.py) mesure l’écartement du pouce. Si le seuil est franchi, [mac_actions.py](src/mac_actions.py) envoie le clic au Mac.
5. [studio.py](src/studio.py) affiche la dernière image et les indications. Le suivi peut continuer pendant que la fenêtre est masquée.

La machine à états de [controller.py](src/controller.py) distingue trois situations. En `ACTIVE`, le mode traite les gestes. En `SELECTING`, la main gauche maintient un choix. En `LOCKED`, le choix a été validé et le même geste ne peut pas le déclencher en boucle.

## Où modifier un comportement ?

Chaque mode est une classe dans [src/intents/](src/intents/). Sa méthode `update` reçoit les gestes. La méthode `render` peut ajouter un dessin à l’image et `key` traite les raccourcis propres au mode.

| Fichier | Responsabilité |
|---|---|
| [base.py](src/intents/base.py) | Gestes maintenus, délais entre actions et détection des balayages. |
| [__init__.py](src/intents/__init__.py) | Registre `INTENTS` qui relie les noms de la configuration aux classes. |
| [mouse.py](src/intents/mouse.py) | Cercle d’accélération, clic, défilement, onglets et bureaux. |
| [drawing.py](src/intents/drawing.py) | Pinceaux, gomme, couleurs, historique et export PNG. |
| [shapes.py](src/intents/shapes.py) | Reconnaissance et correction des droites et des cercles. |
| [volume.py](src/intents/volume.py) | Conversion du pincement en volume et retour de macOS. |
| [shazam.py](src/intents/shazam.py) | Geste qui lance ou arrête le script de karaoké externe. |
| [cube.py](src/intents/cube.py) | Position, rotation, taille et projection du cube. |
| [voice.py](src/intents/voice.py) | Ouverture du projet dans Codex et demande de chat vocal. |

## Réglages et fichiers locaux

[config/gestures.json](config/gestures.json) associe chaque numéro à un mode dans `modes` et chaque action à un geste dans `bindings`. [settings.py](src/settings.py) vérifie ces valeurs. Appuie sur **R** pour les recharger. Redémarre pour la caméra et la taille initiale de la fenêtre.

- Une pose décrit l’index, le majeur, l’annulaire et l’auriculaire, dans cet ordre. `1` signifie levé, `0` replié et `*` indifférent. Ainsi, `1100` correspond à l’index et au majeur levés.
- `navigation.swap_hands` inverse les rôles si la caméra les attribue à l’envers.
- `mouse.radius` règle le rayon du cercle, `mouse.gain` le suivi direct et `mouse.speed` la vitesse supplémentaire en pixels par seconde.
- `drawing` regroupe la palette BGR, les largeurs et les seuils du pincement.

[paths.py](src/paths.py) situe les dossiers à partir de la racine du projet. Le modèle dans `models/`, les erreurs dans `logs/gesture_feedback.log` et les exports dans `drawings/` restent sur le Mac grâce à [.gitignore](.gitignore). [requirements.txt](requirements.txt) liste les dépendances Python. [src/__init__.py](src/__init__.py) et [tests/__init__.py](tests/__init__.py) identifient les deux paquets Python.

## Vérifier les changements

Les tests utilisent les mains simulées de [fixtures.py](tests/fixtures.py). Aucun ne demande l’accès à la webcam physique.

| Commande | Ce qu’elle vérifie |
|---|---|
| `.venv/bin/python -m unittest discover -v` | [Modes et gestes](tests/test_studio.py), [suivi en arrière-plan et reprise caméra](tests/test_background.py). |
| `.venv/bin/python -m tests.window_demo` | [Affichage des six modes](tests/window_demo.py) dans deux tailles de fenêtre. |
| `.venv/bin/python -m tests.startup_demo` | [Démarrage complet](tests/startup_demo.py) de Tk et MediaPipe sur des images simulées. |

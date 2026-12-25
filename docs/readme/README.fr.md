<p align="center"><img src="../img/icon.svg" width="104" alt=""></p>
<h1 align="center">Harvest Macro</h1>
<p align="center">Une petite macro Windows pour Rob Run. Elle attend que les plantes de tes Grow Tables poussent, les récolte et range les sachets dans le coffre. Elle regarde seulement l'écran et appuie sur des touches – elle ne touche pas au jeu.</p>
<p align="center"><a href="../../README.md" title="English"><img src="../flags/en.svg" width="24" alt="English"></a> <a href="README.pl.md" title="Polski"><img src="../flags/pl.svg" width="24" alt="Polski"></a> <a href="README.de.md" title="Deutsch"><img src="../flags/de.svg" width="24" alt="Deutsch"></a> <a href="README.es.md" title="Español"><img src="../flags/es.svg" width="24" alt="Español"></a> <a href="README.fr.md" title="Français"><img src="../flags/fr.svg" width="24" alt="Français"></a> <a href="README.pt.md" title="Português"><img src="../flags/pt.svg" width="24" alt="Português"></a> <a href="README.ru.md" title="Русский"><img src="../flags/ru.svg" width="24" alt="Русский"></a> <a href="README.uk.md" title="Українська"><img src="../flags/uk.svg" width="24" alt="Українська"></a></p>
<p align="center">
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/releases/latest"><b>⬇ Télécharger pour Windows</b></a> &nbsp;·&nbsp;
  <a href="https://yasaiek.github.io/HarvestMacro-RobRun/?lang=fr"><b>🌐 Site web</b></a> &nbsp;·&nbsp;
  <a href="https://github.com/Yasaiek/HarvestMacro-RobRun/issues/new">Signaler un bug</a> &nbsp;·&nbsp;
  <a href="#support">☕ Soutenir</a>
</p>

> [!WARNING]
> **À des fins éducatives uniquement.** Ce projet montre, avec Rob Run comme exemple, comment fonctionnent la lecture d'écran et la commande automatique du clavier et de la souris. Utiliser ce genre de macro dans un jeu en ligne **est interdit par le règlement de la plupart des jeux** et **peut mener à un ban**, parfois définitif. L'auteur n'encourage pas à l'utiliser en jeu et **n'est pas responsable** des bans, de la progression perdue ni d'autres conséquences. Si tu la lances, c'est ta décision et ton risque.

<p align="center"><img src="../img/panel-fr.png" alt="Fenêtre de Harvest Macro" width="820"></p>

**Essaie tout le programme dans ton navigateur, sans l'installer : [yasaiek.github.io/HarvestMacro-RobRun](https://yasaiek.github.io/HarvestMacro-RobRun/?lang=fr#try)**

## Ce qu'elle fait

- **Attend la récolte** : Surveille le message « Harvest » et n'agit que quand la plante est prête.
- **Suit ton trajet** : Table → table → coffre → retour. Autant de tables et de coffres que tu veux.
- **Vide le sac** : Ouvre le coffre, y met les sachets avec Ctrl+clic, puis retourne à la première table.
- **Trajet prêt ou à toi** : Choisis l'un des 6 trajets inclus, ou fais le tien une fois avec F4 et la macro le répète.
- **Mode automatique (bêta)** : aucun trajet à choisir ni à enregistrer. Il vérifie quelles tables tu as, lit les plantes et les améliorations, récolte et remplit le coffre.
- **Montre tout en 3D** : Ta pièce, le personnage, le trajet, une horloge au-dessus de chaque table et la valeur du coffre.
- **Des tables comme les tiennes** : Clique sur une table et change-la tout de suite : ventilateur, pompe, lampe UV et chacun des 6 emplacements : vert, violet, or ou vide.
- **Un coffre comme dans le jeu**: Clique sur le coffre dans la pièce 3D : une fenêtre s'ouvre avec ses emplacements et ses sachets, combien de chaque sorte et ce qu'ils valent. Pour T1, T2 et T3, avec 54, 108 ou 162 emplacements.
- **Discord**: Colle l'adresse d'un webhook et le programme écrit dans ton salon, dans sa langue. Tu choisis la fréquence et le contenu : valeur du coffre, remplissage, tours, gains. Il te prévient aussi quand la macro s'arrête toute seule.
- **12 thèmes, météo et effets** ou tout désactivé en un clic (*Options → Performances*).
- **Une petite fenêtre** : Juste la pièce en 3D, ce qui se passe et la touche à presser. Elle reste au-dessus du jeu.
- **Se corrige toute seule** : Vérifie la boussole et les messages après chaque étape, pour que le trajet ne dévie pas.
- **Rien à installer** : Un seul fichier .exe. Pas d'installateur, pas de Python.
- **8 langues** : Français, anglais, polonais, allemand, espagnol, portugais, russe et ukrainien.
- **Se met à jour toute seule** : Au démarrage, elle récupère la nouvelle version sur GitHub, vérifie son SHA-256 et garde l'ancienne en copie.

## Comment démarrer

1. **Télécharge le .exe.** Récupère HarvestMacro.exe et mets-le dans son propre dossier : tes réglages et trajets sont gardés à côté.
2. **Double-clique dessus.** Rien à installer. Si Windows affiche une fenêtre bleue, clique sur « Informations complémentaires » → « Exécuter quand même ». Le premier démarrage prend quelques secondes.
3. **Choisis un trajet.** Prends un trajet prêt pour ton nombre de tables. Ta pièce est différente ? Appuie sur F4 et enregistre le tien.
4. **Appuie sur F8.** Place-toi à la première table pour que le message « Harvest » s'affiche, puis appuie sur F8. Encore F8 pour arrêter.

Le jeu tourne en administrateur ? Clic droit sur le programme → *Exécuter en tant qu'administrateur*.

**Avec quoi est-ce écrit ?** La fenêtre, les réglages, les trajets et les mises à jour sont en Rust (`src/`) ; la macro elle-même est en Python (`core/macro.py`, `core/auto.py`), et le Python nécessaire est déjà dans le `.exe`. GitHub génère chaque version à partir de ce code.

### Mode automatique (bêta)

Dans la fenêtre principale, passe de *Trajets* à *Automatique*. Il n'y a rien à enregistrer :

1. Place-toi à la table 1 et vise la table jusqu'à voir « Harvest ».
2. Appuie sur **F5** pour un tour d'essai, ou directement sur **F8**.
3. Au premier tour, la macro vérifie chaque emplacement de table et note la couleur des plantes, le ventilateur, la pompe et la lampe dans l'onglet *Tables*. Ensuite, elle attend à la table 1 et repart dès que quelque chose est prêt.

**Ce que ça apporte**  
Tu n'enregistres rien et tu ne choisis pas de trajet. La macro vérifie quelles tables tu as, saute celles qui sont vides et note elle-même la couleur des plantes, le ventilateur, la pompe et la lampe UV. Elle retient quand chaque table sera prête : elle ne part que s'il y a quelque chose à récolter et ne va pas plus loin que nécessaire.

**Comment ça marche**  
Le premier tour sert à découvrir la pièce : la macro s'approche de chaque emplacement de table, regarde si « Harvest » s'affiche, puis ouvre la fenêtre de la table. Elle suit des chemins enregistrés par une personne, les mêmes que ceux des trajets fournis, et la boussole et les cadres corrigent chaque pas. Ensuite, elle attend à la table 1. Elle connaît la pièce avec 6 tables sur deux rangées ; si les tiennes sont placées autrement, enregistre ton propre trajet. Tu peux désactiver ce coup d'œil aux tables dans la fenêtre principale : la macro récolte alors tout de suite.

**Le jeu peut-il la détecter ?**  
Oui, c'est possible. La macro ne lit pas la mémoire du jeu, ne modifie pas ses fichiers et n'y injecte rien : elle fait des captures d'écran et appuie sur des touches via Windows. Mais un jeu peut reconnaître des appuis simulés ou des heures de la même boucle, et d'autres joueurs peuvent te signaler. Le risque de ban est le même qu'avec les trajets, et personne ne peut promettre qu'il n'existe pas.

C'est une version expérimentale. Elle peut se perdre ou s'accrocher à quelque chose, alors garde un œil dessus au début.

### Ton propre trajet

Regarde d'abord les trajets prêts dans l'onglet *Trajets*. Si tes tables sont placées autrement, enregistre le tien :

1. Place-toi à la première table et appuie sur **F4**.
2. Va à chaque table suivante et au coffre, et appuie sur **F4** à chacun.
3. Reviens à la première table et appuie sur **F3**.
4. Appuie sur **F5** pour tester le trajet, puis sur **F8** pour le lancer.

**Ce que tu ne fais pas**

- **Ne récolte pas** (E) : la macro récolte toute seule.
- **N'ouvre ni le coffre ni l'inventaire** et ne déplace pas les sachets : la macro le fait à chaque coffre.
- **N'attends pas** les plantes : fais simplement le trajet une fois.

Pourquoi ? Pendant l'enregistrement, chaque mouvement de souris est gardé comme une rotation de caméra. Bouger le curseur dans l'inventaire ferait dévier le trajet.

### Touches

| Touche | Ce qu'elle fait |
|---|---|
| **F8** | **Début / stop.** Lance la macro : elle attend à la table 1 que la plante soit prête, récolte, suit ton trajet, range les sachets dans le coffre et recommence. Appuie encore pour arrêter ce qui tourne : le travail, le test ou un enregistrement (arrêté ainsi, il n'est pas gardé). |
| **F5** | **Test du trajet.** Fait tout le trajet plusieurs fois sans attendre les plantes (réglage « Tours du test »). Ne récolte que ce qui est prêt, note dans le journal ce qu'elle voit à chaque arrêt et finit par un résumé. |
| **F4** | **Enregistrer un trajet / un point.** Le premier appui, à la table 1 avec le message « Harvest » visible, lance l'enregistrement : tu marches, la macro garde le mouvement. Ensuite, appuie à chaque table suivante et au coffre ; la macro reconnaît l'un ou l'autre grâce au message. |
| **F3** | **Terminer l'enregistrement.** De retour à la table 1, appuie pour terminer et garder le trajet. Ensuite F5 le teste et F8 lance le travail. |
| **F7** | **Calibrer la souris.** Mesure la sensibilité de ta souris sur la boussole avec quelques petits mouvements de caméra, pour des rotations exactes. Ne bouge pas pendant ce temps. Au premier démarrage, ça se fait tout seul. |
| **F6** | **Diagnostic.** Note dans le journal ce que la macro voit à l'instant (message, inventaire, boussole, sachets) et enregistre debug_ramka.bmp et debug_kompas.bmp à côté du programme. Pratique quand quelque chose ne marche pas. |
| **F9** | **Quitter.** Ferme le programme et relâche toutes les touches qu'il maintenait. |
| **E** | **Interagir (récolter, ouvrir le coffre).** La macro la maintient à la table jusqu'à ce que la barre soit pleine (ou l'appuie une fois si le maintien est désactivé), et l'appuie pour ouvrir le coffre. |
| **Z** | **Pressée toutes les quelques minutes.** Pressée toutes les quelques minutes, toujours à un moment calme : en attendant à une table, jamais en récoltant ou en marchant. La fréquence se règle dans les options (0 = jamais). |
| **Esc** | **Fermer l'inventaire.** Une fois les sachets dans le coffre, la macro appuie sur Échap pour fermer l'inventaire et repart. |
| **Ctrl** | **Ctrl + clic.** La macro maintient Ctrl et clique sur les sachets pour les passer d'un coup dans le coffre. Pendant l'enregistrement, s'accroupir avec Ctrl est gardé aussi. |
| **W A S D**, **Shift**, **Space**, **C** | **Déplacement : enregistré avec le trajet.** Pendant l'enregistrement d'un trajet (F4), la macro garde ces touches et la souris, puis les rejoue à l'identique. Elle marche exactement comme tu as marché. |

**Changer les touches :** dans le programme, *Options → Touches* : celles de la macro F3–F9 et celles du jeu E et Z. **Changer la langue :** *Options → Programme*. La première fois, c'est la langue de Windows.

### Compteur anonyme

Le site montre combien de personnes récoltent en ce moment, sur combien de tables, et ce que le programme consomme en moyenne en processeur et en mémoire. Pour cela, le programme envoie toutes les 10 minutes (et au démarrage ou à l'arrêt) : si la macro tourne, le nombre de tables du trajet, le nombre de récoltes, sa consommation moyenne et sa version. Il utilise un numéro au hasard, recréé à chaque démarrage. Ni noms, ni comptes, ni rien du jeu ; les adresses IP ne sont pas enregistrées. Pour que personne ne fausse les chiffres, le serveur garde jusqu'à 3 jours une empreinte de l'adresse et de la date. À désactiver dans *Options → Programme → Compteur anonyme*. Le code du serveur est dans [`worker/`](../../worker/worker.js).

## Questions

**Est-ce autorisé ?**  
Dans la plupart des jeux en ligne, non. Automatiser le jeu enfreint les règles et peut entraîner un bannissement. Ce projet est là pour montrer comment ces outils fonctionnent.

**Est-ce qu'elle s'injecte dans le jeu ou lit sa mémoire ?**  
Non. Elle prend une capture d'une partie de la fenêtre du jeu et regarde les pixels. Les touches et la souris passent normalement par Windows.

**Elle ne voit pas le message ou la boussole.**  
Le jeu doit être visible (fenêtré ou sans bordure). Toutes les résolutions conviennent, de 1280×720 à 4K ; le 16:9 est le plus sûr, les autres formats sont adaptés. Les superpositions (Discord, compteur de FPS) ne doivent cacher ni le milieu de l'écran ni la boussole. Appuie sur F6 pour voir ce que voit la macro ; les détails vont dans makro_harvest_log.txt.

**Windows met en garde contre le fichier .exe.**  
Le fichier n'est pas signé, car un certificat coûte quelques centaines de dollars par an. La première fois, Windows affiche donc une fenêtre bleue : clique sur « Informations complémentaires » → « Exécuter quand même ». Le code est ouvert et chaque version est fournie avec ses sommes SHA-256. Tu préfères voir exactement ce qui tourne ? Le .exe est généré automatiquement à partir du code sur GitHub, et tu peux tout y lire.

**De quoi est faite la fenêtre ?**  
C'est une page contenue dans le fichier de la macro, affichée par Microsoft Edge (ou Chrome) sans barre d'adresse. Elle ne marche que sur ton PC, et rien d'autre ne peut contrôler la macro par ce biais.

<h2 id="support">☕ Soutiens l'auteur</h2>

C'est gratuit et fait par une seule personne sur son temps libre. Si ça t'a intéressé, un café aide bien. Merci ! ♥

<p align="center">
  <a href="https://buycoffee.to/yasai"><img src="https://buycoffee.to/btn/buycoffeeto-btn-primary.svg" alt="buycoffee.to" height="40"></a>&nbsp;
  <a href="https://ko-fi.com/E1E411UW1V"><img src="https://storage.ko-fi.com/cdn/brandasset/v2/support_me_on_kofi_blue.png" alt="Ko-fi" height="40"></a>&nbsp;
  <a href="https://buymeacoffee.com/qvhowcvxc3"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me a Coffee" height="40"></a>
</p>

## Avertissement

À des fins éducatives uniquement. L'utiliser dans un jeu en ligne enfreint ses règles et peut faire bannir ton compte. L'auteur n'encourage pas à l'utiliser et n'est pas responsable des bannissements, de la progression perdue ou d'autres conséquences. Aucun lien avec Rob Run ni avec ses développeurs. Licence MIT.

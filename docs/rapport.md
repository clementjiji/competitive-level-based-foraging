# Rapport de projet

## Groupe
* Jiang clément 21223581
* Rohith RAMASSAMY 2102202334

## Description des choix importants d'implémentation

historique_obs et une liste de liste qui contient le nombre de joueurs adverses par fioles [numero fiole] = nb joueurs

utilisation de positions_prises = set() pour savoir si une case est prise ou non elle est partagés entre les différentest stratégies



## Description des stratégies proposées

### Stratégie 1 — Exploration Aléatoire Uniforme (Stochastique)
Cette stratégie repose sur un processus stochastique décentralisé sans mémoire ni planification. À chaque tick de simulation, chaque agent génère une permutation aléatoire (shuffle) de l'ensemble des fioles disponibles sur la carte. L'agent parcourt cette liste de manière autonome et s'octroie la première position libre détectée de la fiole testée. Cette approche garantit une entropie maximale et une couverture exhaustive de l'espace de recherche, ce qui empêche l'adversaire de construire un modèle prédictif pour contrer les déplacements de l'équipe tout en assurant une répartition naturelle des agents sur toute la grille.

### Stratégie 2 — Répartition
 Cyclique Dynamique (Modulo avec Offset)Il s'agit d'une stratégie stationnaire à rotation aléatoire. L'équipe applique une répartition équitable des agents sur l'ensemble des fioles via un calcul de modulo ($p + \text{offset} \pmod n$). Un "offset" (décalage) est choisi aléatoirement au début de chaque épisode pour l'ensemble de l'équipe, ce qui permet de changer la cible de chaque joueur tout en maintenant une coordination parfaite (les agents ne visent pas tous la même fiole). Si une cible est saturée, l'agent applique une règle de repli déterministe en testant la fiole suivante dans l'ordre cyclique, assurant ainsi qu'aucun agent ne reste immobile.

### Stratégie 3 — Planification Experte (Fixed Plans/Tétu)
Cette stratégie s'appuie sur une connaissance précise de l'environnement de jeu. En reconnaissant la disposition spécifique d'une carte (comme la mixed-map), l'équipe adopte une répartition prédéfinie de ses joueurs, calculée pour cibler les ressources les plus rentables. Ce choix permet de garantir une supériorité numérique là où les enjeux sont forts, assurant par exemple la coopération nécessaire pour remporter les fioles de couleur. Si un adversaire bloque l'accès à une cible prioritaire, l'agent ne reste pas immobile : il active un protocole de repli vers une fiole secondaire.

### Stratégie 4 — Regret Matching
Cette stratégie s'appuie sur la notion de regret cumulé. On maintient une liste `regret_cumule` qui persiste entre les épisodes. Après chaque épisode, on calcule pour chaque distribution prédéfinie le gain hypothétique (combien de fioles elle aurait remportées face à l'observation adverse du tour) et on le compare au gain réel (celui de la distribution effectivement jouée). La différence `gain_hypothétique - gain_réel` est ajoutée au regret cumulé de chaque distribution. Au tour suivant, la sélection se fait via `random.choices` pondéré par les regrets cumulés positifs (les regrets négatifs sont ramenés à 0). Cette méthode converge théoriquement vers un équilibre de Nash : les distributions sous-utilisées accumulent du regret et sont progressivement favorisées, tandis que les mauvaises distributions voient leur regret diminuer.

### Stratégie 5 — Best Response (meilleure réponse)
On définit un ensemble de distributions prédéfinies adaptées à chaque carte (par exemple `[0, 0, 1, 1, 3, 3, 4, 4]` signifie 2 joueurs sur la fiole 0, 2 sur la fiole 1, etc.). À chaque épisode, on évalue chacune de ces distributions contre l'ensemble de l'historique des observations adverses : pour chaque observation passée, on simule combien de fioles la distribution aurait remportées en appliquant les règles de la carte (yellow, red, green, blue ou mixed). La distribution ayant le meilleur score cumulé est sélectionnée de manière déterministe (`scores.index(max(scores))`).

### Stratégie 6 — Hybride Adaptive (Best Response pondéré)
Le principe est identique à la stratégie 5 : on évalue chaque distribution prédéfinie contre l'historique des observations. La différence est dans la sélection : au lieu de prendre systématiquement la meilleure, on utilise `random.choices` avec les scores comme poids. Ainsi, une distribution avec un score de 10 a deux fois plus de chances d'être choisie qu'une distribution avec un score de 5.



## Description des résultats
Comparaison entre les stratégies. Bien indiquer les cartes utilisées.

Blablabla

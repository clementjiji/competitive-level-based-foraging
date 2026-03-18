# -*- coding: utf-8 -*-

# Nicolas, 2026-02-09
from __future__ import absolute_import, print_function, unicode_literals

import random 
import numpy as np
import sys
from itertools import chain


import pygame

from pySpriteWorld.gameclass import Game,check_init_game_done
from pySpriteWorld.spritebuilder import SpriteBuilder
from pySpriteWorld.players import Player
from pySpriteWorld.sprite import MovingSprite
from pySpriteWorld.ontology import Ontology
import pySpriteWorld.glo

from search.grid2D import ProblemeGrid2D
from search import probleme








# ---- ---- ---- ---- ---- ----
# ---- Main                ----
# ---- ---- ---- ---- ---- ----

game = Game()

def init(_boardname=None):
    global player,game
    name = _boardname if _boardname is not None else 'mixed-map'
    #game = Game('./Cartes/' + name + '.json', SpriteBuilder)
    game = Game('Cartes/' + name + '.json', SpriteBuilder)
    game.O = Ontology(True, 'SpriteSheet-32x32/tiny_spritesheet_ontology.csv')
    game.populate_sprite_names(game.O)
    game.fps = 10  # frames per second
    game.mainiteration()
    player = game.player
    
def main():

    #for arg in sys.argv:
    #iterations = 40 # nb de pas max par episode
    #if len(sys.argv) == 2:
    #    iterations = int(sys.argv[1])
    #print ("Iterations: ")
    #print (iterations)
    nom_map = "mixed-map"
    init(nom_map)
    

    
    #-------------------------------
    # Initialisation
    #-------------------------------
    
    nb_lignes = game.spriteBuilder.rowsize
    nb_cols = game.spriteBuilder.colsize
    assert nb_lignes == nb_cols # a priori on souhaite un plateau carre
    lMin=2  # les limites du plateau de jeu (2 premieres lignes utilisees pour stocker le contour)
    lMax=nb_lignes-2
    cMin=2
    cMax=nb_cols-2
   
    
    players = [o for o in game.layers['joueur']]
    nb_players = len(players)


    items = [o for o in game.layers["ramassable"]]  #
    nb_fioles = len(items)

    nb_episodes = 1


    #-------------------------------
    # Fonctions permettant de récupérer les listes des coordonnées
    # d'un ensemble d'objets ou de joueurs
    #-------------------------------

    def item_states(items):
        # donne la liste des coordonnees des items
        return [o.get_rowcol() for o in items]
    
    def player_states(players):
        # donne la liste des coordonnees des joueurs
        return [p.get_rowcol() for p in players]
    


    #-------------------------------
    # Rapport de ce qui est trouve sut la carte
    #-------------------------------
    print("lecture carte")
    print("-------------------------------------------")
    print('joueurs:', nb_players)
    print("fioles:",nb_fioles)
    print("lignes:", nb_lignes)
    print("colonnes:", nb_cols)
    print("-------------------------------------------")

    #-------------------------------
    # Carte demo yellow
    # 2 x 8 joueurs
    # 5 fioles jaunes
    #-------------------------------

    team = [[], []]  # 2 équipes
    for o in players:
        (x, y) = o.get_rowcol()
        if x == 2:  # les joueurs de team0 sur la ligne du haut
            team[0].append(o)
        elif x == 18:  # les joueurs de team1 sur la ligne du bas
            team[1].append(o)

    assert len(team[0]) == len(team[1])  # on veut un match équilibré donc équipe de même taille
    nb_players_team = int(nb_players / 2)

    init_states = [[],[]]
    # print(teamA)
    init_states[0] = player_states(team[0])

    # print(teamB)
    init_states[1] = player_states(team[1])


    #-------------------------------

    #-------------------------------
    # Fonctions definissant les positions legales et placement aléatoire
    #-------------------------------

    def around_pos(pos):
        # donne la liste des positions autour d'une pos (x,y) donnee
        x,y=pos
        return [(x-1,y-1),(x-1,y),(x-1,y+1),(x,y-1),(x,y+1),(x+1,y-1),(x+1,y),(x+1,y+1)]

    def around_pos_free(pos):
        return [pos for pos in around_pos(pos) if legal_position(pos)]

    def busy(pos):
        return around_pos_free(pos) == []

    def legal_position(pos):
        row,col = pos
        # une position legale est dans la carte et pas sur une fiole ni sur un joueur
        return ((pos not in item_states(items)) and (pos not in player_states(players)) and row>lMin and row<lMax-1 and col>=cMin and col<cMax)


    def players_around_item(f):
        """
        :param f: objet fiole
        :return: nombre d'objet de chaque team
        """
        are_here = [0,0]
        pos = f.get_rowcol()
        for i in [0,1]:
            for j in team[i]:
                if j.get_rowcol() in around_pos(pos):
                    are_here[i]+=1
        return are_here


    #--------------------------------
    #Stratégie5
    #--------------------------------

    def observer_position_adverse(items,team,t_adversaire):
        """Nombre de joueur autour des fioles """
        obs = []
        for f in items:
            pos = f.get_rowcol()
            count = 0
            for j in team[t_adversaire]:
                if j.get_rowcol() in around_pos(pos):
                    count += 1
            obs.append(count)
        return obs

    def setrategie5():
        for e in range(nb_episodes):
            priority = [0, 1] if e % 2 == 0 else [1, 0]
            print("Team ",t)
            path = []
            choix_fiole = []
            choix_pos = []
            for t in priority:
                if(e == 0):
                    for i in [2,2,2,1,1]:
                        f = items[i]
                        choix_fiole.append(f)
                        chosen_pos = random.choice(around_pos_free(f.get_rowcol()))
                        choix_pos.append(chosen_pos)
                        pos_player = team[t][p].get_rowcol()
                        print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

                elif(nom_map == "yellow_map"):
                    scores = []
                    strategie_yellow = [[[2,2,2,1,1]],[]]
                    for strat in strategie_yellow:
                        for n in range(len(strat)):
                            scores.append(sum(1 for m, a in zip(strat[n], obs) if m > a))
                    best_score = max(scores)
                    for i in strategie_yellow[best_score]:
                        f = items[i]
                        choix_fiole.append(f)
                        chosen_pos = random.choice(around_pos_free(f.get_rowcol()))
                        choix_pos.append(chosen_pos)
                        pos_player = team[t][p].get_rowcol()
                        print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])


            t_adv = 1 if priority == 0 else 0
            obs = observer_position_adverse(items,team,t_adv)           





    
    # -------------------------------
    # Strategie aleatoire
    # -------------------------------
    # SCORE GLOBAL (tout episode confondu)
    total_score_T0 = 0
    total_score_T1 = 0

    for e in range(nb_episodes):
        priority = [0, 1] if e % 2 == 0 else [1, 0] # pur l'équité
        for t in priority:
            print("Team ",t)
            path = []
            choix_fiole = []
            choix_pos = []
            for p in range(0,nb_players_team):
                f = random.choice(items)
                while busy(f.get_rowcol()): # si plus de place on choisit une autre fiole
                    f = random.choice(items)
                choix_fiole.append(f)
                # choisir une position libre autour de la fiole choisie
                chosen_pos = random.choice(around_pos_free(f.get_rowcol()))
                choix_pos.append(chosen_pos)

                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

                # -------------------------------
                # calcul A* pour le joueur
                # -------------------------------

                g = np.ones((nb_lignes, nb_cols), dtype=bool)  # une matrice remplie par defaut a True

                for i in range(nb_lignes):  # on exclut aussi les bordures du plateau
                    g[0][i] = False
                    g[1][i] = False
                    g[nb_lignes - 1][i] = False
                    g[nb_lignes - 2][i] = False
                    g[i][0] = False
                    g[i][1] = False
                    g[i][nb_lignes - 1] = False
                    g[i][nb_lignes - 2] = False
                prob = ProblemeGrid2D(pos_player, choix_pos[p], g, 'manhattan')
                path.append(probleme.astar(prob, verbose=False))
                print("Chemin trouvé:", path[p])


                #-------------------------------
                # Boucle principale de déplacements
                #-------------------------------

                # on fait bouger le joueur jusqu'à son but
                # en suivant le chemin trouve avec A*

                for i in range(len(path[p])):  # si le joueur n'est pas deja arrive
                    (row, col) = path[p][i]
                    team[t][p].set_rowcol(row, col)
                    print("pos joueur:",  row, col)

                    # mise à jour du pleateau de jeu
                    game.mainiteration()








        # -------------------------------
        # Calcul des scores
        # -------------------------------
        score_eq1 = 0
        score_eq2 = 0
        # Calcul des scores par épisode
        # Dictionnaire pour la mixed-map
        fiole_couleur = {
            (6, 6): "yellow",  (6, 10): "green",  (6, 14): "yellow",
            (10, 6): "red",    (10, 10): "blue",   (10, 14): "red",
            (14, 6): "yellow", (14, 10): "green",  (14, 14): "yellow",
        }

        for o in items:
            nb_j = players_around_item(o) # [nb_team0, nb_team1]
            t0, t1 = nb_j[0], nb_j[1]
            
            # On détermine le type de la fiole actuelle
            if nom_map == "mixed-map":
                couleur = fiole_couleur.get(o.get_rowcol(), "yellow")
            else:
                couleur = nom_map.split('-')[0] 
            winner = None # Par défaut, personne ne gagne

            # 1. Logique JAUNE : min 1 joueur par équipe
            if couleur == "yellow":
                if t0 >= 1 or t1 >= 1:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            # 2. Logique ROUGE : min 2 joueurs par équipe
            elif couleur == "red":
                cond0 = (t0 >= 2)
                cond1 = (t1 >= 2)
                if cond0 or cond1:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            # 3. Logique VERTE : min 3 joueurs au TOTAL
            elif couleur == "green":
                if (t0 + t1) >= 3:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            # 4. Logique BLEUE : règle du "seul contre tous"
            elif couleur == "blue":
                # Cas spécial : un joueur seul contre une équipe qui a la condition (>=2)
                if t0 == 1 and t1 >= 2:
                    winner = 0
                elif t1 == 1 and t0 >= 2:
                    winner = 1
                # Sinon, comportement comme la rouge (majorité si condition >=2 remplie)
                else:
                    cond0 = (t0 >= 2)
                    cond1 = (t1 >= 2)
                    if cond0 or cond1:
                        if t0 > t1: winner = 0
                        elif t1 > t0: winner = 1

            # Attribution du point
            if winner == 0: score_eq1 += 1
            elif winner == 1: score_eq2 += 1
        
        # --- MISE À JOUR DU SCORE GLOBAL ---
        total_score_T0 += score_eq1
        total_score_T1 += score_eq2
        
        print(f"Fin Épisode {e} | Score Journée : T0={score_eq1}, T1={score_eq2}")
        print(f"Score Total Cumulé : T0={total_score_T0}, T1={total_score_T1}")



        # calcul des points
        #TODO
        

        # remettre les joueurs à leur pos initiale a la fin de l'episode

        for i in [0,1]:
            j=0
            for p in team[i]:
                x,y = init_states[i][j]
                p.set_rowcol(x,y)
                j+=1
    print("\n" + "="*30)
    print("MATCH TERMINÉ !")
    print(f"Score Final : Team 0 ({total_score_T0}) - Team 1 ({total_score_T1})")
    
    if total_score_T0 > total_score_T1:
        print("VICTOIRE FINALE : TEAM 0 ! ")
    elif total_score_T1 > total_score_T0:
        print("VICTOIRE FINALE : TEAM 1 ! ")
    else:
        print("ÉGALITÉ PARFAITE ! ")

    pygame.quit()

    
    #-------------------------------

    
   

if __name__ == '__main__':
    main()
    



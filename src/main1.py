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

    nb_episodes = 3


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
    
    def compter_distrib(strat):
        """transorme une liste ([joueur] = fiole assigner) en ([fiole] = nbjoueur)"""
        d = [0] * nb_fioles
        for fi in strat:
            d[fi] += 1
        return d

    def choisir_pos_libre(fiole_pos, positions_prises):
        """Choisit une position libre autour d'une fiole en excluant les positions déjà prises"""
        libres = [p for p in around_pos_free(fiole_pos) if p not in positions_prises]
        if not libres:
            libres = around_pos_free(fiole_pos)
        return random.choice(libres)

    def setrategie5(t, e, historique_obs):
        choix_fiole = []
        choix_pos = []
        positions_prises = set()
        print("Team ",t)
        if e == 0 or len(historique_obs) == 0:
            if nom_map in ["yellow-map", "red-map"]:
                strat_defaut = [0, 0, 1, 1, 3, 3, 4, 4]
            elif nom_map == "blue-map":
                strat_defaut = [0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7]
            elif nom_map == "green-map":
                strat_defaut = [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7]
            elif nom_map == "mixed-map":
                strat_defaut = [0,0,1,1,2,2,3,3,4,5,5,6,6,7,7,8,8]
            for p in range(nb_players_team):
                fi = strat_defaut[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "yellow-map"):
            # 8 joueurs, 5 fioles jaunes (row 10: cols 4,7,10,13,16 = F0..F4)
            # Règle: majorité gagne (min 1 joueur suffit)
            # Avec 8 joueurs → 2 par fiole sur 4 fioles (abandon 1)
            strategie_yellow = [
                [0, 0, 1, 1, 3, 3, 4, 4],  # abandon F2 centre     → {F0:2, F1:2, F3:2, F4:2}
                [1, 1, 2, 2, 3, 3, 4, 4],  # abandon F0 gauche     → {F1:2, F2:2, F3:2, F4:2}
                [0, 0, 1, 1, 2, 2, 3, 3],  # abandon F4 droite     → {F0:2, F1:2, F2:2, F3:2}
                [0, 0, 2, 2, 3, 3, 4, 4],  # abandon F1            → {F0:2, F2:2, F3:2, F4:2}
                [0, 0, 1, 1, 2, 2, 4, 4],  # abandon F3            → {F0:2, F1:2, F2:2, F4:2}
                [0, 0, 0, 0, 4, 4, 4, 4],  # flancs extrêmes ×4   → {F0:4, F4:4}
                [2, 2, 2, 2, 2, 2, 2, 2],  # tout sur F2 centre    → {F2:8}
                [0, 0, 2, 2, 2, 2, 4, 4],  # F0+F2(×4)+F4         → {F0:2, F2:4, F4:2}
            ]

            scores = []
            for strat in strategie_yellow:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m > a)
                scores.append(score)

            best_idx = scores.index(max(scores))
            best_strat = strategie_yellow[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "blue-map"):
            # 17 joueurs, 8 fioles bleues
            # F0=(7,7)  F1=(7,10)  F2=(7,13)   ← ligne haute
            # F3=(10,7)            F4=(10,13)   ← milieu (pas de centre)
            # F5=(13,7) F6=(13,10) F7=(13,13)   ← ligne basse
            # Règle: m > a  OU  (m==1 ET a>=2) → "lone wolf" : 1 seul bat une meute!
            # 17 joueurs → 2 par fiole + 1 extra (couverture totale possible)
            strategie_blue = [
                # 2 par fiole + extra sur F0 → couverture totale
                [0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7],  # {F0:3, F1-F7:2}
                # 2 par fiole + extra sur F7 → couverture totale
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],  # {F7:3, F0-F6:2}
                # Lone wolf (1 seul) sur F1-F7 + masse sur F0 → bat tout adversaire ≥2/fiole
                [0,0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7],  # {F0:10, F1-F7:1}
                # Concentration top (F0-F3 avec 4 chacun) + lone wolf F4
                [0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4],  # {F0:4, F1:4, F2:4, F3:4, F4:1}
                # Coins (F0,F2,F5,F7) avec 4 chacun + lone wolf F1
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,1],  # {F0:4, F1:1, F2:4, F5:4, F7:4}
                # Abandon F6, renforcement reste → {F0:3,F1:2,F2:2,F3:2,F4:2,F5:3,F7:3}
                [0,0,0,1,1,2,2,3,3,4,4,5,5,5,7,7,7],
                # Abandon F1, renforcement reste → {F0:3,F2:2,F3:2,F4:2,F5:3,F6:2,F7:3}
                [0,0,0,2,2,3,3,4,4,5,5,5,6,6,7,7,7],
            ]

            scores = []
            for strat in strategie_blue:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m > a or (m==1 and a == 2))
                scores.append(score)

            best_idx = scores.index(max(scores))
            best_strat = strategie_blue[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "red-map"):
            # 8 joueurs, 5 fioles rouges (même layout que yellow)
            # Règle: m >= 2 ET m > a → DOIT avoir >=2 pour qualifier (1 seul = inutile!)
            # Max 4 fioles couvertes avec 2 chacun (2×4=8)
            strategie_red = [
                [0, 0, 1, 1, 3, 3, 4, 4],  # abandon F2 centre     → {F0:2, F1:2, F3:2, F4:2}
                [1, 1, 2, 2, 3, 3, 4, 4],  # abandon F0 gauche     → {F1:2, F2:2, F3:2, F4:2}
                [0, 0, 1, 1, 2, 2, 3, 3],  # abandon F4 droite     → {F0:2, F1:2, F2:2, F3:2}
                [0, 0, 2, 2, 3, 3, 4, 4],  # abandon F1            → {F0:2, F2:2, F3:2, F4:2}
                [0, 0, 1, 1, 2, 2, 4, 4],  # abandon F3            → {F0:2, F1:2, F2:2, F4:2}
                [0, 0, 0, 0, 1, 1, 1, 1],  # domination F0+F1 ×4  → {F0:4, F1:4}
                [2, 2, 2, 3, 3, 3, 4, 4],  # bloc droite ×3+×2    → {F2:3, F3:3, F4:2}
                [0, 0, 0, 1, 1, 1, 3, 3],  # bloc gauche ×3+×2    → {F0:3, F1:3, F3:2}
            ]

            scores = []
            for strat in strategie_red:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m >= 2 and m > a)
                scores.append(score)

            best_idx = scores.index(max(scores))
            best_strat = strategie_red[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "green-map"):
            # 17 joueurs, 8 fioles vertes
            # F0=(7,4)  F1=(7,10)  F2=(7,16)   ← ligne haute
            # F3=(10,7)            F4=(10,13)   ← milieu
            # F5=(13,4) F6=(13,10) F7=(13,16)  ← ligne basse
            # Règle: m+a >= 3 ET m > a → besoin de 3 joueurs TOTAL pour activer
            # Clé: 3 seuls → auto-victoire (3+0=3>=3, 3>0). 2 vs 1 → victoire (3>=3, 2>1)
            strategie_green = [
                # Couverture totale (2 par fiole + F7 avec 3) → {F0-F6:2, F7:3}
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],
                # Ligne haute renforcée (F0,F1,F2 avec 3) → garantit sans adversaires
                [0,0,0,1,1,1,2,2,2,3,3,4,4,5,6,7,7],  # {F0:3,F1:3,F2:3,F3:2,F4:2,F5:1,F6:1,F7:2}
                # Ligne basse renforcée (F5,F6,F7 forts) → {F0:2,F1:2,F2:1,F3:1,F4:1,F5:3,F6:3,F7:4}
                [0,0,1,1,2,3,4,5,5,5,6,6,6,7,7,7,7],
                # Coins uniquement (F0,F2,F5,F7) très forts → garantit auto-victoire sur coins
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,7],  # {F0:4, F2:4, F5:4, F7:5}
                # Milieu renforcé (F3 et F4 dominés) → {F0:1,F1:1,F2:1,F3:6,F4:5,F5:1,F6:1,F7:1}
                [0,1,2,3,3,3,3,3,3,4,4,4,4,4,5,6,7],
                # Abandon milieu (F3,F4=0), tout sur pourtour → {F0:3,F1:3,F2:3,F5:3,F6:3,F7:2}
                [0,0,0,1,1,1,2,2,2,5,5,5,6,6,6,7,7],  # {F0:3,F1:3,F2:3,F5:3,F6:3,F7:2}
                # Concentration extrême sur F1 (centre-haut) → {F1:17}
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ]

            scores = []
            for strat in strategie_green:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m+a >= 3 and m > a)
                scores.append(score)

            best_idx = scores.index(max(scores))
            best_strat = strategie_green[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "mixed-map"):
            # 17 joueurs, 9 fioles (grille 3×3)
            # F0=(6,6):yellow   F1=(6,10):green   F2=(6,14):yellow
            # F3=(10,6):red     F4=(10,10):blue   F5=(10,14):red
            # F6=(14,6):yellow  F7=(14,10):green  F8=(14,14):yellow
            # Yellow: 1 suffit | Red: besoin >=2 | Green: 3 total requis | Blue: lone wolf
            strategie_mixed = [
                # Équilibré (2 partout sauf F4 lone wolf) → {F0:2,F1:2,F2:2,F3:2,F4:1,F5:2,F6:2,F7:2,F8:2}
                [0,0,1,1,2,2,3,3,4,5,5,6,6,7,7,8,8],
                # Focus rouges (F3,F5 avec 4) → {F0:1,F1:2,F2:1,F3:4,F4:1,F5:4,F6:1,F7:2,F8:1}
                [0,1,1,2,3,3,3,3,4,5,5,5,5,6,7,7,8],
                # Focus verts (F1,F7 avec 4, garantit green) → {F0:1,F1:4,F2:1,F3:2,F4:1,F5:2,F6:1,F7:4,F8:1}
                [0,1,1,1,1,2,3,3,4,5,5,6,7,7,7,7,8],
                # Coins yellow renforcés (F0,F2 avec 3) → {F0:3,F1:2,F2:3,F3:2,F4:1,F5:2,F6:1,F7:2,F8:1}
                [0,0,0,1,1,2,2,2,3,3,4,5,5,6,7,7,8],
                # Rouges+verts forts (F1,F3,F5,F7 avec 3) → {F0:2,F1:3,F2:1,F3:3,F4:1,F5:3,F6:1,F7:3,F8:0}
                [0,0,1,1,1,2,3,3,3,4,5,5,5,6,7,7,7],
                # Masse sur rouges (F3,F5 avec 5) → {F0:1,F1:1,F2:1,F3:5,F4:1,F5:5,F6:1,F7:1,F8:1}
                [0,1,2,3,3,3,3,3,4,5,5,5,5,5,6,7,8],
                # Focus bas (F5,F6,F7,F8 renforcés) → {F0:0,F1:0,F2:0,F3:0,F4:1,F5:4,F6:4,F7:4,F8:4}
                [4,5,5,5,5,6,6,6,6,7,7,7,7,8,8,8,8],
            ]

            fiole_couleur = {
                                (6, 6): "yellow",  (6, 10): "green",  (6, 14): "yellow",
                                (10, 6): "red",    (10, 10): "blue",   (10, 14): "red",
                                (14, 6): "yellow", (14, 10): "green",  (14, 14): "yellow",
                            }

            def fiole_gagnee(m, a, couleur):
                """Est-ce que je gagne cette fiole avec m joueurs contre a adversaires ?"""
                if couleur == "yellow":
                    return m > a
                elif couleur == "red":
                    return m >= 2 and m > a
                elif couleur == "green":
                    return (m + a) >= 3 and m > a
                elif couleur == "blue":
                    return m > a or (m == 1 and a >= 2)
                return False

            scores = []
            for strat in strategie_mixed:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    for fi in range(len(items)):
                        m = distrib[fi]
                        a = obs[fi]
                        couleur = fiole_couleur.get(items[fi].get_rowcol(), "yellow")
                        if fiole_gagnee(m, a, couleur):
                            score += 1
                scores.append(score)

            best_idx = scores.index(max(scores))
            best_strat = strategie_mixed[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player", p, "from", pos_player, "to fiole", f.get_rowcol(), "at", chosen_pos)

        deplacer_equipe(t, choix_pos)

          





    
    # -------------------------------
    # Fonction de déplacement (commune à toutes les stratégies)
    # -------------------------------
    def deplacer_equipe(t, choix_pos):
        """Déplace les joueurs de l'équipe t vers leurs positions choisies"""
        for p in range(nb_players_team):
            pos_player = team[t][p].get_rowcol()
            g = np.ones((nb_lignes, nb_cols), dtype=bool)
            for i in range(nb_lignes):
                g[0][i] = False
                g[1][i] = False
                g[nb_lignes - 1][i] = False
                g[nb_lignes - 2][i] = False
                g[i][0] = False
                g[i][1] = False
                g[i][nb_lignes - 1] = False
                g[i][nb_lignes - 2] = False
            prob = ProblemeGrid2D(pos_player, choix_pos[p], g, 'manhattan')
            chemin = probleme.astar(prob, verbose=False)
            for (row, col) in chemin:
                team[t][p].set_rowcol(row, col)
                game.mainiteration()

    # -------------------------------
    # Stratégie équipe 0 (à définir)
    # -------------------------------
    def strategie_equipe0(t, e, obs):
        """Stratégie pour l'équipe 0 - à personnaliser"""
        choix_pos = []
        positions_prises = set()
        # Par défaut : stratégie aléatoire (chaque joueur va vers une fiole random)
        for p in range(nb_players_team):
            f = random.choice(items)
            chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
            positions_prises.add(chosen_pos)
            choix_pos.append(chosen_pos)
            print("Team", t, "Player", p, "->", f.get_rowcol(), "at", chosen_pos)
        deplacer_equipe(t, choix_pos)

    # -------------------------------
    # Boucle principale
    # -------------------------------
    # Dictionnaire pour la mixed-map
    fiole_couleur = {
        (6, 6): "yellow",  (6, 10): "green",  (6, 14): "yellow",
        (10, 6): "red",    (10, 10): "blue",   (10, 14): "red",
        (14, 6): "yellow", (14, 10): "green",  (14, 14): "yellow",
    }

    total_score_T0 = 0
    total_score_T1 = 0
    historique_obs = []

    for e in range(nb_episodes):
        # 1. Les deux équipes jouent
        strategie_equipe0(0, e, historique_obs)
        setrategie5(1, e, historique_obs)

        # 2. Observer ce que l'adversaire a fait
        obs = observer_position_adverse(items, team, 0)
        historique_obs.append(obs)

        # 3. Calcul des scores de cet épisode
        score_eq0 = 0
        score_eq1 = 0
        for o in items:
            nb_j = players_around_item(o)
            t0, t1 = nb_j[0], nb_j[1]

            if nom_map == "mixed-map":
                couleur = fiole_couleur.get(o.get_rowcol(), "yellow")
            else:
                couleur = nom_map.split('-')[0]
            winner = None

            if couleur == "yellow":
                if t0 >= 1 or t1 >= 1:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            elif couleur == "red":
                cond0 = (t0 >= 2)
                cond1 = (t1 >= 2)
                if cond0 or cond1:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            elif couleur == "green":
                if (t0 + t1) >= 3:
                    if t0 > t1: winner = 0
                    elif t1 > t0: winner = 1

            elif couleur == "blue":
                if t0 == 1 and t1 >= 2:
                    winner = 0
                elif t1 == 1 and t0 >= 2:
                    winner = 1
                else:
                    cond0 = (t0 >= 2)
                    cond1 = (t1 >= 2)
                    if cond0 or cond1:
                        if t0 > t1: winner = 0
                        elif t1 > t0: winner = 1

            if winner == 0: score_eq0 += 1
            elif winner == 1: score_eq1 += 1

        total_score_T0 += score_eq0
        total_score_T1 += score_eq1
        print(f"Episode {e} | Score : T0={score_eq0}, T1={score_eq1} | Cumulé : T0={total_score_T0}, T1={total_score_T1}")

        # 4. Remettre les joueurs à leur position initiale pour l'épisode suivant
        for i in [0, 1]:
            for j, p in enumerate(team[i]):
                x, y = init_states[i][j]
                p.set_rowcol(x, y)
        game.mainiteration()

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
    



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
    game.fps = 1000  # frames per second
    game.mainiteration()
    player = game.player
    
def main():

    #for arg in sys.argv:
    #iterations = 40 # nb de pas max par episode
    #if len(sys.argv) == 2:
    #    iterations = int(sys.argv[1])
    #print ("Iterations: ")
    #print (iterations)
    nom_map = "yellow-map"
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

    nb_episodes = 30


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
    
    #-------------------------
    #stratégie 1
    #-------------------------
    def strategie1(t, e, items, team, nb_players_team,positions_prises):
        choix_pos = []
        n_joueurs = len(team[t])

        for p in range(n_joueurs):
            # 1. On crée une copie de la liste des fioles pour ce joueur précis
            fioles_a_tester = list(items)
            # 2. On les mélange : l'ordre de test sera aléatoire (Uniforme)
            random.shuffle(fioles_a_tester)
            
            target_trouvee = False
            
            # 3. Le joueur parcourt sa liste mélangée une par une
            for fiole in fioles_a_tester:
                # On vérifie s'il y a de la place autour de CETTE fiole
                possibilites = [pos for pos in around_pos_free(fiole.get_rowcol()) 
                                if pos not in positions_prises]
                
                if possibilites:
                    # On a trouvé de la place !
                    target = random.choice(possibilites)
                    positions_prises.add(target)
                    choix_pos.append(target)
                    target_trouvee = True
                    break # On sort de la boucle 'for fiole', on a notre destination
            
            # 4. Sécurité : si après avoir testé TOUTES les fioles, aucune n'a de place
            if not target_trouvee:
                choix_pos.append(team[t][p].get_rowcol()) # Reste sur place

        deplacer_equipe(t, choix_pos)

    #-------------------------
    #strategie2
    #-------------------------

    def strategie2(t, e, historique_obs,positions_prises):
        """
        Stratégie 2 - Modulo avec point de départ aléatoire.
        L'équipe reste coordonnée mais change de cibles à chaque épisode.
        """
        choix_pos = []
        #positions_prises = set()
        
        n_joueurs = len(team[t])
        n_fioles = len(items)

        # 1. On choisit un point de départ aléatoire pour cet épisode
        # Exemple : si offset = 2, le Joueur 0 ira à la fiole 2.
        offset = random.randint(0, n_fioles - 1)

        for p in range(n_joueurs):
            # 2. Répartition cyclique avec décalage
            # On ajoute l'offset avant de faire le modulo
            idx_fiole = (p + offset) % n_fioles 
            fiole_cible = items[idx_fiole]
            
            # 3. Tentative de placement avec repli (Fallback)
            # Si la fiole choisie est pleine, on cherche la suivante
            pos = None
            for tentative in range(n_fioles):
                fiole_testee = items[(idx_fiole + tentative) % n_fioles]
                pos = choisir_pos_libre(fiole_testee.get_rowcol(), positions_prises)
                
                if pos:
                    positions_prises.add(pos)
                    break # On a trouvé une place, on sort de la boucle de tentative
                
            # 4. Sécurité : si vraiment aucune fiole n'a de place
            if not pos:
                pos = team[t][p].get_rowcol()
                
            choix_pos.append(pos)
            
        deplacer_equipe(t, choix_pos)


    def strategie2b(t, e, historique_obs,positions_prises):
            n_joueurs = len(team[t])
            choix_pos = []

            # Ton dictionnaire de plans (très bien pensé !)
            plans_de_jeu = {
                "yellow-map": [0, 0, 1, 1, 2, 2, 3, 4],
                "red-map":    [0, 0, 0, 1, 1, 1, 2, 2],
                "blue-map":   [0, 1, 2, 3, 4, 5, 6, 7],
                "green-map":  [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 4],
                "mixed-map":  [4, 4, 4, 1, 1, 1, 7, 7, 7, 0, 2, 3, 5, 6, 8, 0, 2]
            }

            # Sélection du plan ou modulo par défaut
            if nom_map in plans_de_jeu:
                indices_cibles = plans_de_jeu[nom_map]
            else:
                indices_cibles = [p % len(items) for p in range(n_joueurs)]

            for p in range(n_joueurs):
                # ÉTAPE A : On récupère la cible PRIORITAIRE du plan
                idx_plan = indices_cibles[p % len(indices_cibles)]
                fiole_prioritaire = items[idx_plan]
                
                target = None
                
                # 1. On tente d'abord la fiole du plan
                libres = [pos for pos in around_pos_free(fiole_prioritaire.get_rowcol()) 
                        if pos not in positions_prises]
                
                if libres:
                    target = random.choice(libres)
                else:
                    # ÉTAPE B : REPLI ALÉATOIRE (si le plan est bloqué)
                    # On mélange toutes les fioles pour en chercher une autre
                    autres_fioles = list(items)
                    random.shuffle(autres_fioles)
                    
                    for f_secours in autres_fioles:
                        if f_secours == fiole_prioritaire: continue # On l'a déjà testée
                        
                        libres_secours = [pos for pos in around_pos_free(f_secours.get_rowcol()) 
                                        if pos not in positions_prises]
                        if libres_secours:
                            target = random.choice(libres_secours)
                            break # On a trouvé une fiole de secours !

                # ÉTAPE C : Validation finale
                if target:
                    positions_prises.add(target)
                    choix_pos.append(target)
                else:
                    # Sécurité absolue : on reste sur place
                    choix_pos.append(team[t][p].get_rowcol())
            
            deplacer_equipe(t, choix_pos)

        
    #--------------------------------
    #strategie3
    #--------------------------------

    def calculer_utilite_fictitious(couleur, mes_j, pred_adv):
        # On calcule la marge (de combien on gagne ou perd)
        marge = mes_j - pred_adv
        
        if couleur == "yellow":
            # On gagne si marge > 0. On ajoute un petit bonus pour chaque joueur 
            # supplémentaire pour encourager la sécurité.
            return (1.0 + mes_j * 0.01) if marge > 0 else 0.0
        
        elif couleur == "red":
            if mes_j < 2: return 0.0
            return (1.0 + mes_j * 0.01) if marge > 0 else 0.0
        
        elif couleur == "green":
            # On vérifie la condition de 3 joueurs total
            if (mes_j + pred_adv) < 3: return 0.0
            return (1.0 + mes_j * 0.01) if marge > 0 else 0.0
        
        elif couleur == "blue":
            # Cas spécial "Seul contre tous"
            if mes_j == 1 and pred_adv >= 2: return 2.0 # Très rentable !
            if mes_j >= 2 and marge > 0: return 1.0
            return 0.0
        
        return 0.0

    def setrategie3(t, e, historique_obs,positions_prises):
    
        #Stratégie 3 - Fictitious Play (Apprentissage par meilleures réponses)"""
        choix_pos = []
        
        # 1. Premier épisode ou pas d'historique : Aléatoire
        if e == 0 or len(historique_obs) == 0:
            indices_cibles = [random.randint(0, nb_fioles - 1) for _ in range(nb_players_team)]
        else:
            # 2. Moyenne empirique (Croyances sur l'adversaire)
            # On transforme l'historique en matrice numpy pour calculer la moyenne par colonne
            prediction_adverse = np.mean(historique_obs[-3:], axis=0)

            # 3. Best Response (Construction de l'équipe joueur par joueur)
            indices_cibles = []
            mes_joueurs_simules = np.zeros(nb_fioles)
            
            for _ in range(nb_players_team):
                best_fiole = 0
                max_utilite = -1e9
                
                for i in range(nb_fioles):
                    # On teste l'utilité si on ajoute un joueur sur la fiole i
                    nb_j_test = mes_joueurs_simules[i] + 1
                    pred_adv = prediction_adverse[i]
                    
                    # Récupération de la couleur
                    pos_fiole = items[i].get_rowcol()
                    couleur = fiole_couleur.get(pos_fiole, nom_map.split('-')[0])
                    
                    utilite = calculer_utilite_fictitious(couleur, nb_j_test, pred_adv)
                    
                    # On peut ajouter un petit bonus de proximité pour départager les égalités
                    if utilite > max_utilite:
                        max_utilite = utilite
                        best_fiole = i
                
                indices_cibles.append(best_fiole)
                mes_joueurs_simules[best_fiole] += 1

        # 4. Attribution des positions physiques
        for p in range(nb_players_team):
            idx_f = indices_cibles[p]
            f = items[idx_f]
            pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
            if pos:
                positions_prises.add(pos)
            choix_pos.append(pos)
            
        deplacer_equipe(t, choix_pos)

    #--------------------------------
    #fonctio pour la Stratégie5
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
        """Choisit une position libre autour d'une fiole en excluant les positions déjà prises.
        Retourne None si aucune position libre (joueur ne sera pas compté)."""
        libres = [p for p in around_pos_free(fiole_pos) if p not in positions_prises]
        if not libres:
            return None
        return random.choice(libres)

    #--------------------------------
    # Stratégie 0 — Aléatoire
    #--------------------------------
    def strategie0(t, positions_prises):
        """Chaque joueur choisit une fiole au hasard. Si la fiole est pleine, il en choisit une autre."""
        choix_pos = []
        print("Team ", t)
        for p in range(nb_players_team):
            f = random.choice(items)
            chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
            # Si la fiole est pleine, en choisir une autre
            tentatives = 0
            while chosen_pos is None and tentatives < nb_fioles:
                f = random.choice(items)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                tentatives += 1
            if chosen_pos is not None:
                positions_prises.add(chosen_pos)
            choix_pos.append(chosen_pos)
            print("Player ", p, " going to fiole ", f.get_rowcol(), " at ", chosen_pos)
        deplacer_equipe(t, choix_pos)

    #--------------------------------
    #Stratégie5
    #--------------------------------
    def strategie5(t, e, historique_obs, positions_prises):
        choix_fiole = []
        choix_pos = []
        print("Team ",t)
        if e == 0 or len(historique_obs) == 0:
            strat_defaut = [random.randint(0, nb_fioles - 1) for _ in range(nb_players_team)]
            for p in range(nb_players_team):
                fi = strat_defaut[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "yellow-map"):

            strategie_yellow = [
                [0, 0, 1, 1, 3, 3, 4, 4],
                [1, 1, 2, 2, 3, 3, 4, 4],
                [0, 0, 1, 1, 2, 2, 3, 3],
                [0, 0, 2, 2, 3, 3, 4, 4],
                [0, 0, 1, 1, 2, 2, 4, 4], 
                [0, 0, 0, 0, 4, 4, 4, 4],  
                [2, 2, 2, 2, 2, 2, 2, 2], 
                [0, 0, 2, 2, 2, 2, 4, 4],  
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
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "blue-map"):
            strategie_blue = [
                [0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7],
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],  
                [0,0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7],
                [0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4], 
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,1], 
                [0,0,0,1,1,2,2,3,3,4,4,5,5,5,7,7,7],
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
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "red-map"):
            strategie_red = [
                [0, 0, 1, 1, 3, 3, 4, 4], 
                [1, 1, 2, 2, 3, 3, 4, 4],
                [0, 0, 1, 1, 2, 2, 3, 3],  
                [0, 0, 2, 2, 3, 3, 4, 4], 
                [0, 0, 1, 1, 2, 2, 4, 4], 
                [0, 0, 0, 0, 1, 1, 1, 1], 
                [2, 2, 2, 3, 3, 3, 4, 4], 
                [0, 0, 0, 1, 1, 1, 3, 3], 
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
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "green-map"):
            strategie_green = [
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],
                [0,0,0,1,1,1,2,2,2,3,3,4,4,5,6,7,7],
                [0,0,1,1,2,3,4,5,5,5,6,6,6,7,7,7,7],
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,7],
                [0,1,2,3,3,3,3,3,3,4,4,4,4,4,5,6,7],
                [0,0,0,1,1,1,2,2,2,5,5,5,6,6,6,7,7], 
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
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "mixed-map"):
            strategie_mixed = [
                [0,0,1,1,2,2,3,3,4,5,5,6,6,7,7,8,8],
                [0,1,1,2,3,3,3,3,4,5,5,5,5,6,7,7,8],
                [0,1,1,1,1,2,3,3,4,5,5,6,7,7,7,7,8],
                [0,0,0,1,1,2,2,2,3,3,4,5,5,6,7,7,8],
                [0,0,1,1,1,2,3,3,3,4,5,5,5,6,7,7,7],
                [0,1,2,3,3,3,3,3,4,5,5,5,5,5,6,7,8],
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
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player", p, "from", pos_player, "to fiole", f.get_rowcol(), "at", chosen_pos)

        deplacer_equipe(t, choix_pos)


    #---------------------------------
    #strategie6
    #---------------------------------

    def choisir_avec_regret(scores):
        scores_sans_neg = [i if i>=0 else 0 for i in scores]
        a_un_zero = 0
        for i in range(len(scores_sans_neg)):
            if(scores_sans_neg[i] != 0):
                a_un_zero = 1
                break
        
        if(a_un_zero == 0):
            return random.randint(0,len(scores)-1)

        else:
            index_scores = [i for i in range(len(scores))]
            return random.choices(index_scores,weights=scores_sans_neg)[0]


    def strategie6(t, e, historique_obs, positions_prises):
        choix_fiole = []
        choix_pos = []
        print("Team ",t)
        if e == 0 or len(historique_obs) == 0:
            strat_defaut = [random.randint(0, nb_fioles - 1) for _ in range(nb_players_team)]
            for p in range(nb_players_team):
                fi = strat_defaut[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "yellow-map"):
            strategie_yellow = [
                [0, 0, 1, 1, 3, 3, 4, 4], 
                [1, 1, 2, 2, 3, 3, 4, 4], 
                [0, 0, 1, 1, 2, 2, 3, 3], 
                [0, 0, 2, 2, 3, 3, 4, 4], 
                [0, 0, 1, 1, 2, 2, 4, 4],
                [0, 0, 0, 0, 4, 4, 4, 4],  
                [2, 2, 2, 2, 2, 2, 2, 2], 
                [0, 0, 2, 2, 2, 2, 4, 4],  
            ]

            scores = []
            for strat in strategie_yellow:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m > a)
                scores.append(score)

            best_idx = choisir_avec_regret(scores)
            best_strat = strategie_yellow[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "blue-map"):
            strategie_blue = [
                [0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7],  
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],  
                [0,0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7],  
                [0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4], 
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,1],  
                [0,0,0,1,1,2,2,3,3,4,4,5,5,5,7,7,7],
                [0,0,0,2,2,3,3,4,4,5,5,5,6,6,7,7,7],
            ]

            scores = []
            for strat in strategie_blue:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m > a or (m==1 and a == 2))
                scores.append(score)

            best_idx = choisir_avec_regret(scores)
            best_strat = strategie_blue[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "red-map"):
            strategie_red = [
                [0, 0, 1, 1, 3, 3, 4, 4], 
                [1, 1, 2, 2, 3, 3, 4, 4], 
                [0, 0, 1, 1, 2, 2, 3, 3], 
                [0, 0, 2, 2, 3, 3, 4, 4], 
                [0, 0, 1, 1, 2, 2, 4, 4], 
                [0, 0, 0, 0, 1, 1, 1, 1], 
                [2, 2, 2, 3, 3, 3, 4, 4],  
                [0, 0, 0, 1, 1, 1, 3, 3], 
            ]

            scores = []
            for strat in strategie_red:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m >= 2 and m > a)
                scores.append(score)

            best_idx = choisir_avec_regret(scores)
            best_strat = strategie_red[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "green-map"):
            strategie_green = [
                [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],
                [0,0,0,1,1,1,2,2,2,3,3,4,4,5,6,7,7],
                [0,0,1,1,2,3,4,5,5,5,6,6,6,7,7,7,7],
                [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,7], 
                [0,1,2,3,3,3,3,3,3,4,4,4,4,4,5,6,7],
                [0,0,0,1,1,1,2,2,2,5,5,5,6,6,6,7,7],
                [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
            ]

            scores = []
            for strat in strategie_green:
                distrib = compter_distrib(strat)
                score = 0
                for obs in historique_obs:
                    score += sum(1 for m, a in zip(distrib, obs) if m+a >= 3 and m > a)
                scores.append(score)

            best_idx = choisir_avec_regret(scores)
            best_strat = strategie_green[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        elif(nom_map == "mixed-map"):
            strategie_mixed = [
                [0,0,1,1,2,2,3,3,4,5,5,6,6,7,7,8,8],
                [0,1,1,2,3,3,3,3,4,5,5,5,5,6,7,7,8],
                [0,1,1,1,1,2,3,3,4,5,5,6,7,7,7,7,8],
                [0,0,0,1,1,2,2,2,3,3,4,5,5,6,7,7,8],
                [0,0,1,1,1,2,3,3,3,4,5,5,5,6,7,7,7],
                [0,1,2,3,3,3,3,3,4,5,5,5,5,5,6,7,8],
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

            best_idx = choisir_avec_regret(scores)
            best_strat = strategie_mixed[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player", p, "from", pos_player, "to fiole", f.get_rowcol(), "at", chosen_pos)

        deplacer_equipe(t, choix_pos)

    # -------------------------------
    # Fonction de calcul de gain (commune à strat 4, 5, 6)
    # -------------------------------

    def fiole_gagnee_calc(m, a, couleur):
        """Est-ce que je gagne cette fiole avec m joueurs contre a adversaires ?"""
        if couleur == "yellow":
            return m > a and m >= 1
        elif couleur == "red":
            return m >= 2 and m > a
        elif couleur == "green":
            return (m + a) >= 3 and m > a
        elif couleur == "blue":
            return (m == 1 and a >= 2) or (m >= 2 and m > a)
        return False

    def calculer_gain_strat(distrib, obs):
        """Calcule le nombre de fioles gagnées par une distribution face à une observation."""
        score = 0
        if nom_map == "mixed-map":
            for fi in range(len(items)):
                couleur = fiole_couleur.get(items[fi].get_rowcol(), "yellow")
                if fiole_gagnee_calc(distrib[fi], obs[fi], couleur):
                    score += 1
        else:
            couleur = nom_map.split('-')[0]
            for m, a in zip(distrib, obs):
                if fiole_gagnee_calc(m, a, couleur):
                    score += 1
        return score

    # -------------------------------
    # strategie 4 — Regret Matching
    # -------------------------------

    def strategie4(t, e, historique_obs, regret_cumule, strategies_predefinies, dernier_idx, positions_prises):
        """
        regret_cumule : liste persistante de taille len(strategies_predefinies), initialisée à [0, 0, ...]
        dernier_idx : liste mutable [idx] pour stocker l'index de la dernière stratégie jouée (-1 si aucune)
        positions_prises : set partagé entre les deux équipes
        """
        choix_fiole = []
        choix_pos = []
        print("Team ", t)

        # Mise à jour des regrets avec l'observation du tour précédent
        if dernier_idx[0] >= 0 and len(historique_obs) > 0:
            obs_dernier = historique_obs[-1]
            distrib_jouee = compter_distrib(strategies_predefinies[dernier_idx[0]])
            gain_reel = calculer_gain_strat(distrib_jouee, obs_dernier)
            for i, strat in enumerate(strategies_predefinies):
                distrib = compter_distrib(strat)
                gain_hypo = calculer_gain_strat(distrib, obs_dernier)
                regret_cumule[i] += gain_hypo - gain_reel

        if e == 0 or len(historique_obs) == 0:
            # Episode 0 : stratégie aléatoire, pas de regret
            dernier_idx[0] = -1
            strat_defaut = [random.randint(0, nb_fioles - 1) for _ in range(nb_players_team)]
            for p in range(nb_players_team):
                fi = strat_defaut[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        else:
            # Episode 1+ : choisir avec les regrets cumulés
            best_idx = choisir_avec_regret(regret_cumule)
            dernier_idx[0] = best_idx
            best_strat = strategies_predefinies[best_idx]

            for p in range(nb_players_team):
                fi = best_strat[p]
                f = items[fi]
                choix_fiole.append(f)
                chosen_pos = choisir_pos_libre(f.get_rowcol(), positions_prises)
                if chosen_pos is not None:
                    positions_prises.add(chosen_pos)
                choix_pos.append(chosen_pos)
                pos_player = team[t][p].get_rowcol()
                print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

        deplacer_equipe(t, choix_pos)



    
    
    # -------------------------------
    # Fonction de déplacement (commune à toutes les stratégies)
    # -------------------------------
    def deplacer_equipe(t, choix_pos):
        """Déplace les joueurs de l'équipe t vers leurs positions choisies.
        Si choix_pos[p] est None, le joueur ne bouge pas (pas compté)."""
        for p in range(nb_players_team):
            if choix_pos[p] is None:
                print("Player", p, "ne peut pas se placer (fiole pleine)")
                continue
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
    historique_obs_T0 = []  # équipe 0 observe l'équipe 1
    historique_obs_T1 = []  # équipe 1 observe l'équipe 0

    # --- Initialisation pour strategie4 ---
    # Choisir les stratégies prédéfinies selon la map
    if nom_map == "yellow-map":
        strategies_T0 = [
            [0, 0, 1, 1, 3, 3, 4, 4],
            [1, 1, 2, 2, 3, 3, 4, 4],
            [0, 0, 1, 1, 2, 2, 3, 3],
            [0, 0, 2, 2, 3, 3, 4, 4],
            [0, 0, 1, 1, 2, 2, 4, 4],
            [0, 0, 0, 0, 4, 4, 4, 4],
            [2, 2, 2, 2, 2, 2, 2, 2],
            [0, 0, 2, 2, 2, 2, 4, 4],
        ]
    elif nom_map == "red-map":
        strategies_T0 = [
            [0, 0, 1, 1, 3, 3, 4, 4],
            [1, 1, 2, 2, 3, 3, 4, 4],
            [0, 0, 1, 1, 2, 2, 3, 3],
            [0, 0, 2, 2, 3, 3, 4, 4],
            [0, 0, 1, 1, 2, 2, 4, 4],
            [0, 0, 0, 0, 1, 1, 1, 1],
            [2, 2, 2, 3, 3, 3, 4, 4],
            [0, 0, 0, 1, 1, 1, 3, 3],
        ]
    elif nom_map == "blue-map":
        strategies_T0 = [
            [0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7],
            [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],
            [0,0,0,0,0,0,0,0,0,0,1,2,3,4,5,6,7],
            [0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4],
            [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,1],
            [0,0,0,1,1,2,2,3,3,4,4,5,5,5,7,7,7],
            [0,0,0,2,2,3,3,4,4,5,5,5,6,6,7,7,7],
        ]
    elif nom_map == "green-map":
        strategies_T0 = [
            [0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,7],
            [0,0,0,1,1,1,2,2,2,3,3,4,4,5,6,7,7],
            [0,0,1,1,2,3,4,5,5,5,6,6,6,7,7,7,7],
            [0,0,0,0,2,2,2,2,5,5,5,5,7,7,7,7,7],
            [0,1,2,3,3,3,3,3,3,4,4,4,4,4,5,6,7],
            [0,0,0,1,1,1,2,2,2,5,5,5,6,6,6,7,7],
            [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        ]
    elif nom_map == "mixed-map":
        strategies_T0 = [
            [0,0,1,1,2,2,3,3,4,5,5,6,6,7,7,8,8],
            [0,1,1,2,3,3,3,3,4,5,5,5,5,6,7,7,8],
            [0,1,1,1,1,2,3,3,4,5,5,6,7,7,7,7,8],
            [0,0,0,1,1,2,2,2,3,3,4,5,5,6,7,7,8],
            [0,0,1,1,1,2,3,3,3,4,5,5,5,6,7,7,7],
            [0,1,2,3,3,3,3,3,4,5,5,5,5,5,6,7,8],
            [4,5,5,5,5,6,6,6,6,7,7,7,7,8,8,8,8],
        ]

    strategies_T1 = strategies_T0
    regret_cumule_T0 = [0] * len(strategies_T0)
    regret_cumule_T1 = [0] * len(strategies_T1)
    dernier_idx_T0 = [-1]
    dernier_idx_T1 = [-1]

    for e in range(nb_episodes):
        # 1. Les deux équipes jouent (ordre alterné chaque épisode)
        positions_prises = set()  # partagé entre les deux équipes
        if e % 2 == 0:
            #strategie6(1, e, historique_obs_T1, positions_prises)
            #strategie2(1, e, historique_obs_T1,positions_prises)
            #strategie1(1, e, items, team, nb_players_team,positions_prises)
            #setrategie3(1, e, historique_obs_T1,positions_prises)
            #strategie5(1, e, historique_obs_T1, positions_prises)
            #strategie4(1, e, historique_obs_T1, regret_cumule_T1, strategies_T0, dernier_idx_T1, positions_prises)
            strategie2b(1, e, historique_obs_T1,positions_prises)
            strategie0(0, positions_prises)
        else:
            strategie0(0, positions_prises)
            #strategie4(1, e, historique_obs_T1, regret_cumule_T1, strategies_T0, dernier_idx_T1, positions_prises)
            #strategie5(1, e, historique_obs_T1, positions_prises)
            #strategie6(1, e, historique_obs_T1, positions_prises)
            #strategie2(1, e, historique_obs_T1,positions_prises)
            #strategie1(1, e, items, team, nb_players_team,positions_prises)
            #setrategie3(1, e, historique_obs_T1,positions_prises)
            strategie2b(1, e, historique_obs_T1,positions_prises)

        # 2. Chaque équipe observe l'autre
        historique_obs_T0.append(observer_position_adverse(items, team, 1))  # T0 observe T1
        historique_obs_T1.append(observer_position_adverse(items, team, 0))  # T1 observe T0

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
    



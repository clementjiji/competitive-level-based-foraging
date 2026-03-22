def setrategie3(t, e, historique_obs):
    
        #Stratégie 3 - Fictitious Play (Apprentissage par meilleures réponses)"""
        choix_pos = []
        positions_prises = set()
        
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

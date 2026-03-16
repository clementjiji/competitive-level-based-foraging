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


def Strategie1(nb_episodes,nb_players_team,nom_map,items,around_pos_free,team,nb_lignes,nb_cols,game):

  for e in range(nb_episodes):
    equipe = [0,1]
    for t in equipe:
      print("Team",t)
      path = []
      choix_fiole = []
      choix_pos = []
      for p in range(0,nb_players_team):
        if(nom_map == "yellow-map"):
          for f in items:
            choix_fiole.append(f)
            chosen_pos = random.choice(around_pos_free(f.get_rowcol()))
            choix_pos.append(chosen_pos)
            pos_player = team[t][p].get_rowcol()
            print("Player ", p, " starting from ", pos_player, " going to potion ", choix_fiole[p].get_rowcol(), " at ", choix_pos[p])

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
          path.append(probleme.astar(prob, verbose=False))
          print("Chemin trouvé:", path[p])
          
          for i in range(len(path[p])): 
            (row, col) = path[p][i]
            team[t][p].set_rowcol(row, col)
            print("pos joueur:",  row, col)

            game.mainiteration()

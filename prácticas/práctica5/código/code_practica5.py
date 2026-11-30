import WebGUI
import HAL
import Frequency
import numpy as np
import math


#--Variables necesarias
mapa = np.zeros((400, 400)) #--> Mapa vacío que luego rellenaremos (valor prueba)


#--BUCLE PRINCIPAL
while True:
    Frequency.tick(50)



     #-------------------TOMA DE DATOS---------------------

    #--Leer el sensor del laser para que pueda percibir los objetos
    laser = HAL.getLaserData()
    distances = laser.values #--> Valores del laser
    n = len(distances) #--> Número de rayos del laser
    #--Ángulos extremos
    ang_min = laser.minAngle
    ang_max = laser.maxAngle
    
    pose = HAL.getOdom() #--> Pide al robot dónde está y hacia dónde mira en ese momento
    x = pose.x #--> Coordenanda X
    y = pose.y #--> Coordenanda Y
    yaw = pose.yaw #--> Ángulo (hacia dónde apunta el robot respecto a los ejes del mundo)

    #--Pasar las coordenadas DEL ROBOT a rejilla
    #  --> Lo necesitamos porque el mapa es una MATRIZ
    cx, cy = WebGUI.worldToGrid(x, y)

 
    #-------------------ACTUALIZACIÓN DEL MAPA-----------------------

    #--Pecorrer cada rayo del laser
    for i, d in enumerate(distances): 

        #--Descartar las lecturas del laser que no sirven
        if math.isinf(d) or d <= 0:
            continue

       

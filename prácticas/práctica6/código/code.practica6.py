import WebGUI
import HAL
import Frequency
import numpy as np
import math


#--PARÁMETROS NECESARIOS
#--Definir número máximo y mínimo de partículas para crear la nube
N_MAX = 2000
N_MIN = 200


#--CARGAR MAPA
arrayMap = WebGUI.getMap('/resources/exercises/montecarlo_laser_loc/images/mapgrannyannie.png') #--> Devuelve una matriz numpy con los datos de la imagen en una matriz de 3 dimensiones  y de canales R, G, B, A
    #--> Sabemos que tiene las dimensiones 1012 X 1012 (print(arrayMap.shape))

mapa = arrayMap[:, :, 0] #--> Cogemos todas las filas y columnas y elegimos el canal 0 (rojo)
#--> Sabemos que 0: ocupado y 1: libre



#--INICIALIZAR LAS PARTÍCULAS

particulas = np.zeros((N_MAX, 3)) #--> Matriz donde meteremos cada partícula (2000) con sus coordenadas y el angulo (x, y, angle)

#--Llenar matriz
for i in range(N_MAX):

    while(True): #--> Repetir bucle hasta encontrar una celda libre
        
        #--Sortear aleatoriamente la casilla a evaluar
        fila = np.random.randint(0, mapa.shape[0])
        col = np.random.randint(0, mapa.shape[1])

        #--Comprobar si está libre
        if mapa[fila, col] == 1:
            break

    #--Hacer el ángulo aleatorio entre 0 y 2pi
    angulo = np.random.uniform(0, 2 * np.pi)

    #--Pasar las coordenadas (x, y) de píxeles a metros
    x, y, yaw = WebGUI.mapToPose(col, fila, angulo)

    #--Asignar la casilla y el ángulo a cada valor correspondiente convertido
    particulas[i, 0] = x
    particulas[i, 1] = y
    particulas[i, 2] = yaw


pose_anterior = HAL.getOdom() #--> Guardar posición anterior del robot para luego poder actualizarla



#-------------------------------------------------------------------------



#--BUCLE PRINCIPAL
while True:
    Frequency.tick(50)

    #------------------LEER SENSORES DEL ROBOT---------------------

    laser = HAL.getLaserData() #--> Datos del sensor del laser
    pose = HAL.getOdom() #--> Pose del robot con coordenadas aproximadas y ángulo


    #------------------PREDICCIÓN, ODOMETRÍA-----------------------

    #--Calcular el movimiento estimado del robot:
    #  Debemos calcular la diferencia entre la pose actual y la anterior
    diferencia_x = pose.x - pose_anterior.x
    diferencia_y = pose.y - pose_anterior.y



    #----------------------CORRECCIÓN------------------------



    #--------------ESTIMACIÓN DE LA POSICIÓN---------------------



    #--------------------VISUALIZACIÓN---------------------

    #WebGUI.showParticles(particulas) #--> Muestra la nube de partículas en la interfaz



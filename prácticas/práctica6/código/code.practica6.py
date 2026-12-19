import WebGUI
import HAL
import Frequency
import numpy as np
import math


#--PARÁMETROS NECESARIOS

#--Definir número máximo y mínimo de partículas para crear la nube
N_MAX = 400
N_MIN = 50

#--Para el ruido o un posible error o desviación
SIGMA_GIRO = 0.02 #--> Desviación típica del ruido en cada giro
SIGMA_AVANCE = 0.02 #--> Desviación típica del ruido en la distancia

UMBRAL_AVANCE = 0.01 #--> Distancia mínima (1 cm) que tiene que haberse movido el robot para que nos fiemos de la dirección en la que se movió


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


#_________________________________________________________________________


#--Función para normalizar el ángulo
def normalizar(angulo):
    return (angulo + np.pi) % (2 * np.pi) - np.pi
        #--> Lleva un ángulo al rango [-pi, pi]


#_________________________________________________________________________



#--BUCLE PRINCIPAL
while True:
    Frequency.tick(50)

    #------------------LEER SENSORES DEL ROBOT---------------------

    laser = HAL.getLaserData() #--> Datos del sensor del laser
    pose = HAL.getOdom() #--> Pose del robot con coordenadas aproximadas y ángulo


    #------------------PREDICCIÓN, ODOMETRÍA-----------------------

    #--Calcular el movimiento estimado del robot:
    #  Debemos calcular la diferencia entre la pose actual y la anterior
    #  para comprobar lo que ha avanzado
    diferencia_x = pose.x - pose_anterior.x
    diferencia_y = pose.y - pose_anterior.y

    # ** A tener en cuenta **
    # --> avance: Distancia recorrida
    # --> giro1: Girar hasta apuntar hacia el destino (cuánto gira antes de avanzar)
    # --> giro2: Girar lo que falte hasta el ángulo final (orientación final)

    #--Calcular la distancia recorrida (mediante Pitágoras)
    #  --> R = raiz cuadrada de diferencia_x² + diferencia_y²
    avance = np.sqrt(diferencia_x**2 + diferencia_y**2)

    #--Comprobar si el avance del robot supera la distancia mínima que tiene que haberse movido para que nos fiemos de su dirección 
    if avance > UMBRAL_AVANCE:
        giro1 = normalizar(np.arctan2(diferencia_y, diferencia_x) - pose_anterior.yaw)
            # --> dirección hacia el destino − hacia dónde miraba
    else:
        giro1 = 0.0 #--> NO hay dirección hacia la que ponerse porque no se ha desplazado
    
    giro2 = normalizar((pose.yaw - pose_anterior.yaw) - giro1)
        # --> giro total - giro1

    #--Ahora debemos aplicársela a cada partícula para que se mueva lo mismo que el robot
    for i in range(len(particulas)):    

        #--Giro inicial
        angulo = particulas[i, 2] + giro1 + np.random.normal(0, SIGMA_GIRO)
        #--> A dónde miran las partículas antes de moverse mas una pequeña desviación aleatoria porque no sabemos al 100% el movimiento del robot, la odometría no es exacta

        #--Avance en la dirección en la que mira
        d = avance + np.random.normal(0, SIGMA_AVANCE) #--> Distancia que avanza esa partícula + su error
        #  Ahora definimos el movimiento en los ejes de cada partícula
        particulas[i, 0] += d * np.cos(angulo)
        particulas[i, 1] += d * np.sin(angulo)

        #--Giro final
        particulas[i, 2] = normalizar(angulo + giro2 + np.random.normal(0, SIGMA_GIRO)) #--> Se guarda el giro realmente usando el giro total del robot y el ángulo calculado previamente


    pose_anterior = pose #--> Actualizar la pose anterior


    #----------------------CORRECCIÓN------------------------

    #--Debemos poner PESO a cada partícula en función de donde es más probable que se encuentre el robot
    #--Convertiremos el error de cada partícula en un número que sea alto si encaja bien y bajo si encaja mal

    #--Por cada partícula debemos comparar el láser real con el que mediría ella (el simulado) y sumamos las diferencias absolutas
    for particula in range(len(particulas)): 

        for rayo in laser:
            #--Comprobar que la celda no esté ocupada


    
    #-----------------REMUESTREO + ajuste adaptativo--------------------



    #--------------ESTIMACIÓN DE LA POSICIÓN---------------------



    #--------------------VISUALIZACIÓN---------------------

    WebGUI.showParticles(particulas.tolist()) #--> Muestra la nube de partículas en la interfaz


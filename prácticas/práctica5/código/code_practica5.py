import WebGUI
import HAL
import Frequency
import numpy as np
import math


#--PARÁMETROS
P_OC = 0.84 #--> Probabilidad de que la casilla esté ocupada (el rayo choca)
P_FREE = 0.45 #--> Misma probabilidad pero orientada a las casillas libres
P_MIN, P_MAX = 0.05, 0.95 #--> Límites de las probabilidades para que no sean tan seguras
MAX_RANGE = 10.0 #--> Alcance máximo del laser

ALTO, ANCHO = 970, 1500 #--> Dimensiones que exige el mapa

mapa = np.full((ALTO, ANCHO), 0.5) #--> Mapa vacío que luego rellenaremos empezamos con todas las probabilidades al 50%


#_____________________________________________________________________________



#--REGLA DE BAYES: ACTUALIZAR LA PROBABILIDAD DE UN EVENTO CUANDO LLEGA NUEVA INFORMACIÓN O EVIDENCIA --> P(A|B) = P(B|A) · P(A) / P(B)
#  Regla completa: P(A|B) = P(B|A) · P(A) / P(B|A)·P(A) + P(B|¬A)·P(¬A)

#  P(A) (prior)	        p
#  P(A|B) (posterior)	p_nueva	
#  B (la evidencia)	    p_l	
def bayes(p, p_l): #--> Combina la probabilidad actual p con la de la nueva lectura p_n y aplica la saturación
    #--Transformamos la formula general adaptandola a la práctica
    p_nueva = (p_l * p) / (p_l * p + (1 - p_l) * (1 - p))
    return min(max(p_nueva, P_MIN), P_MAX) #--> Recorta p_nueva para que nunca salga de los límites del rango


#---------------------------------------------------------------------------


#--Función para saber qué casillas atraviesa el rayo
def casillas_tocadas(x0, y0, x1, y1): #--> (x0, y0) es el punto de inicio y (x1, y1) el punto del final y debemos calcular las casillas intermedias que han tocado el rayo
    celdas = []

    #--Definir cuanto se va a avanzar en total en cada eje
    dx = abs(x1 - x0) #--> Cantidad de columnas
    dy = abs(y1 - y0) #--> Cantidad de filas

    #--Definir sentido de avance de cada eje
    if x0 < x1:
        sx = 1 #--> Derecha
    else:
        sx = -1 #--> Izquierda

    if y0 < y1:
        sy = 1 #--> Arriba
    else:
        sy = -1 #--> Abajo

    #--Error acumulado, indica  la desviación que tendríamos respecto a la recta si se diera el paso en DIAGONAL
    error = dx - dy #--> Compara lo que avanzamos en x con lo que avanzamos en y


    #--Bucle para meter las casillas de una en una hasta llegar al final
    while True:
        celdas.append((x0, y0)) #--> Metemos la casilla actual en la lista

        if x0 == x1 and y0 == y1: #--> Si ya hemos llegado al final
            break

        #--En cada paso se pregunta si se ha desviado de la recta más de medio paso --> error = e2 / 2
        #  Variable que decide si hay que moverse y en qué eje
        e2 = 2 * error

        if e2 > -dy:
            error -= dy
            x0 += sx #--> Actualizar coordenada x

        if e2 < dx:
            error += dx
            y0 += sy #--> Actualizar coordenada y

    return celdas


#---------------------------------------------------------------------------


#--Función que comprueba si la casilla por la que va a pasar el robot está dentro del mapa/matriz
def dentroMapa(u, v):
    if 0 <= v < mapa.shape[0] and 0 <= u < mapa.shape[1]:
        return True;
    else:
        return False



#_____________________________________________________________________________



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
    punto_inicial = WebGUI.poseToMap(x, y, 0)
    cx, cy = int(punto_inicial[0]), int(punto_inicial[1]) #--> Convertimos a enteros

 
    #-------------------ACTUALIZACIÓN DEL MAPA-----------------------


    #--Pecorrer cada rayo del laser
    for i, d in enumerate(distances): #--> i: índice y d: distancia

        #--Descartar las lecturas del laser que no sirven
        if math.isinf(d) or d <= 0:
            continue

        #--Ángulo de cada rayo respecto al robot y respecto al mundo
        a = ang_min + i * (ang_max - ang_min) / (n - 1) #--> Empieza en el primer rayo y va avanzando
                #--> (ang_max - ang_min) nº de ángulo totales
                #--> (n - 1) nº de huecos entre cada rayo
        angulo_global = yaw + a #--> Ángulo respecto al mundo, juntamos las dos perspectivas
                #--> yaw: Cuánto está girado el robot respecto al mundo (hacia dónde mira)
                #--> a: Cuánto está girado el rayo respecto al robot (cuánto se desvía de su frente)

        #--¿Ha chocado con algo?
        if d < MAX_RANGE:
            choque = True
        else:
            choque = False

        d = min(d, MAX_RANGE)
        
        #--Calculamos las coordenadas finales del robot
        px = x + d * math.cos(angulo_global)
        py = y + d * math.sin(angulo_global)
 
        #--Punto final del rayo (metros) y su casilla
        punto_final = WebGUI.poseToMap(px, py, 0) #--> Lo pasamos a la rejilla
        fx, fy = int(punto_final[0]), int(punto_final[1]) #--> En entero

        #--Calculamos las celdas intermedias que han tocado el rayo
        celdas = casillas_tocadas(cx, cy, fx, fy)

        #--Calculamos la probabilidad
        for (u, v) in celdas[:-3]: #--> Recorre todos los elementos menos el último, porque es el final

            if dentroMapa(u, v): #--> Si son válidas...

                #--Actualizamos la probabilidad de la casilla actual utilizando bayes, usamos la información que tenemos con la probabilidad de que una casilla esté libre
                mapa[v, u] = bayes(mapa[v, u], P_FREE) #--> La matriz numpy es de tipo [fila, columnas]

        #--Si el robot chocó
        if choque:
            u, v = celdas[-1] #--> Último elemento de la lista (la ocupada)
            if dentroMapa(u, v): #--> Es válido
                mapa[v, u] = bayes(mapa[v, u], P_OC) #--> Actualizamos probabilidad (ahora con la probabilidad de que esté ocupada)
                


    #-------------------MOVIMIENTO----------------------


    #--Lista donde se guardarán los rayos que cuentan como "a delante"
    frente = [] 
    
    #--Recorrer los 360 rayos con su índice
    for i, dd in enumerate(distances):
        a = ang_min + i * (ang_max - ang_min) / (n - 1) #--> Actualizamos el ángulo
        a = math.atan2(math.sin(a), math.cos(a)) #--> Normalizar para que el ángulo quede en el rango de -pi y pi

        #--Comprobar si cada rayo se mantiene en el frente (va recto el robot)
        #  --> Mas allá de 30º desde el centro ya no cuenta como frente
        if abs(a) < math.radians(30):
            frente.append(dd)
         

    #--Si hay algo a menos de un metro girar, si no, continuar recto
    if frente and min(frente) < 1.0: 
        HAL.setV(0.0)
        HAL.setW(0.5) #--> GIRAR
    else:
        HAL.setV(1.5)
        HAL.setW(0.0)


    #-------------------VISUALIZACIÓN-----------------------


    imagen_mapa = (255 * (1 - mapa)).astype(np.uint8)
    WebGUI.setUserMap(imagen_mapa) #--> Mostrar por pantalla


    

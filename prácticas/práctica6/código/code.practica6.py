import WebGUI
import HAL
import Frequency
import numpy as np
import math
import time


#--PARÁMETROS NECESARIOS

#--Definir número máximo y mínimo de partículas para crear la nube
N_MAX = 400
N_MIN = 50

#--Para el ruido o un posible error o DESVIACIÓN
SIGMA_GIRO = 0.02 #--> Desviación típica del ruido en cada giro
SIGMA_AVANCE = 0.02 #--> Desviación típica del ruido en la distancia

#--Para el REMUESTREO
SIGMA_POS_REMUESTREO = 0.05   #--> Ruido en x e y (metros) que se añade a las copias
SIGMA_ANG_REMUESTREO = 0.03   #--> Ruido en el ángulo (radianes) que se añade a las copias

#--Para la parte adaptativa
DIM_POS = 0.5 #--> Dimensiones de la posición en metros (0,5 m × 0,5 m)
DIM_ANG = np.radians(30) #--> (rad) La vuelta completa se divide en 12 porciones
POR_CASILLA = 20 #--> Por cada casilla distinta que ocupa la nube, pedimos 20 partículas


UMBRAL_AVANCE = 0.01 #--> Distancia mínima (1 cm) que tiene que haberse movido el robot para que nos fiemos de la dirección en la que se movió

#--Para la corrección con el láser
PASO_RAYOS = 10    #--> Usamos 1 de cada 10 rayos del láser (más rápido)
ESCALA = 0.3       #--> Cuánto penaliza el error al calcular el peso (hay que ajustarla probando)
ERROR_MAX = 10.0   #--> Error que damos a una partícula fuera del mapa o en una pared


#--Para el movimiento del robot

velocity = 0.5 #--> Velocidad lineal/angular del robot
MAX_DISTANCE = 0.45 #--> Distancia límite a la que el robot se puede acercar a un obstáculo
estado = "RECTO" #--> Para gestionar el movimiento del robot por estados (movimientos)
obstaculo = False #--> Para comprobar si el robot está muy cerca del obstáculo



#--CARGAR MAPA
arrayMap = WebGUI.getMap('/resources/exercises/montecarlo_laser_loc/images/mapgrannyannie.png') #--> Devuelve una matriz numpy con los datos de la imagen en una matriz de 3 dimensiones  y de canales R, G, B, A
    #--> Sabemos que tiene las dimensiones 1012 X 1012 (print(arrayMap.shape))

mapa = arrayMap[:, :, 0] #--> Cogemos todas las filas y columnas y elegimos el canal 0 (rojo)
#--> Sabemos que 0: ocupado y 1: libre


#--Resolución del mapa (metros que mide un píxel), deducida con mapToPose
#  (El guión bajo significa ignorar un valor que devuelve una función y que no necesitamos usar)
xa, ya, _ = WebGUI.mapToPose(0, 0, 0)
xb, yb, _ = WebGUI.mapToPose(1000, 0, 0)
RESOLUCION = np.hypot(xb - xa, yb - ya) / 1000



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



#--FUNCIONES EXTERNAS NECESARIAS

#--Función para normalizar el ángulo
def normalizar(angulo):
    return (angulo + np.pi) % (2 * np.pi) - np.pi
        #--> Lleva un ángulo al rango [-pi, pi]


#------------------------------------------------------------------------


#--Función que dice si una posición del mundo (en metros) cae en una celda libre
def celda_libre(x, y):

    coords_pixel = WebGUI.poseToMap(x, y, 0) #--> Pasar de de metros a píxeles
    col = int(round(coords_pixel[0]))
    fila = int(round(coords_pixel[1]))

    #--Fuera del mapa: no es válida
    if fila < 0 or fila >= mapa.shape[0] or col < 0 or col >= mapa.shape[1]:
        return False

    if mapa[fila, col] == 1: #--> Está libre
        return True
    
    return False


#------------------------------------------------------------------------


#--Función que devuelve cuántos metros recorre un rayo desde la partícula hasta chocar con algo
#  --> Es la medida simulada de un rayo desde una partícula
#  Necesitamos esta función porque el láser real da las distancias, y para comparar una partícula con el robot necesitamos que la partícula también tenga distancias
def distancia_rayo(x, y, yaw, angulo_rayo, rango_max):

    # - (x, y, yaw): Pose de la partícula
    # - angulo_rayo: Ángulo de un rayo respecto al frente del robot
    # - rango_max: Alcance máximo del láser

    paso = RESOLUCION * 5 #--> (Inicialización) Metros que mide un píxel
    r = 0.0

    #--Repite mientras no haya llegado al alcance máximo del láser
    while r < rango_max:

        #--Calcular el punto del rayo a r metros
        px = x + r * np.cos(yaw + angulo_rayo)
        py = y + r * np.sin(yaw + angulo_rayo)

        #--Pasar ese punto de metros a píxeles
        coords_pixel = WebGUI.poseToMap(px, py, 0)
        col = int(round(coords_pixel[0]))
        fila = int(round(coords_pixel[1]))

        #--Fuera del mapa: lo tratamos como obstáculo
        if fila < 0 or fila >= mapa.shape[0] or col < 0 or col >= mapa.shape[1]:
            return r

        #--Celda ocupada: el rayo choca aquí
        if mapa[fila, col] == 0:
            return r

        r += paso #--> Si la celda estaba libre, avanza un píxel y vuelve


    #--Si el rayo NO ha chocado con nada en todo su alcance, devuelve directamente el rango máximo
    return rango_max


# Con esta función tendríamos LA DISTANCIA HASTA LA PARED MÁS CERCANA EN CADA DIRECCIÓN QUE ES LO QUE MEDIRÍA UN LASER COLOCADO AHÍ
# --> POR TANTO, LA PARTÍCULA PASARÍA A TENER TAMBIÉN UNA LISTA DE DISTANCIAS DEL MISMO TIPO QUE LA DEL ROBOT, Y YA SE PUEDEN COMPARAR !!!


#------------------------------------------------------------------------


#--Función para mover el robot
#--* Utilizar código de la práctica 1 para moverlo aleatoriamente * 
def mover(laser):
    global estado, inicio, sentido, duracion, obstaculo

    #--Nos aseguramos de que todos los láseres estén activos
    #  Si hay alguno no activo, se pasará a la siguiente iteración del bucle
    if len(laser.values) != 180:
        return


    HAL.setV(velocity) #--> Ir recto al principio


    #--Comprobar si cada laser sobrepasa el límite de distancia
    for l in laser.values:
        if l <= MAX_DISTANCE:
            obstaculo = True #--> El robot está a punto de colisionar
            break

    
    #--MÁQUINA DE ESTADOS, MOVIMIENTOS DEL ROBOT
    if estado == "RECTO": #--> Ir RECTO

        inicio = time.time()
        #--El robot debe mantenerse en ese movimiento 2 segundos
        while time.time() - inicio < 2:
            HAL.setV(velocity)
            if obstaculo == True: #--> Cada vez que se detecte un obstáculo se activará la máquina de estados
                estado = "RETROCEDER"
                obstaculo = False #--> Reset de la variable
                break #--> Se sale del bucle para cambiar de movimiento


    if estado == "RETROCEDER": #--> RETROCEDER

        #--> En este estado no validaremos if obstaculo == True ya que los láseres se encuentran únicamente en la parte delantera del robot

        inicio = time.time()
        #--El robot debe mantenerse en ese movimiento 1 segundos
        while time.time() - inicio < 1:
            HAL.setV(-velocity)
        estado = "DERRECHA"


    if estado == "DERRECHA": #--> Girar a la DERRECHA
        
        inicio = time.time()
        #--El robot debe mantenerse en ese movimiento 2 segundos
        while time.time() - inicio < 2:
            HAL.setW(velocity)
            if obstaculo == True: #--> Cada vez que se detecte un obstáculo se activará la máquina de estados
                estado = "IZQUIERDA"
                obstaculo = False #--> Reset de la variable
                break #--> Se sale del bucle para cambiar de movimiento


    if estado == "IZQUIERDA": #--> Girar a la IZQUIERDA

        inicio = time.time()
        #--El robot debe mantenerse en ese movimiento 2 segundos
        while time.time() - inicio < 2:
            HAL.setW(-velocity)
            if obstaculo == True: #--> Cada vez que se detecte un obstáculo se activará la máquina de estados
                estado = "RECTO"
                obstaculo = False #--> Reset de la variable
                break #--> Se sale del bucle para cambiar de movimiento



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

    #--Preparar el láser real (una sola vez por iteración, es el mismo para todas las partículas
    RANGO_MAX = laser.maxRange #--> El alcance máximo del láser

    n_rayos = len(laser.values) #--> Cuántos rayos tiene el láser

    angulos_todos = laser.minAngle + np.arange(n_rayos) * (laser.maxAngle - laser.minAngle) / (n_rayos - 1)
    #--> Ángulo de todos los rayos, repartido uniformemente entre el ángulo mínimo y el máximo del láser

    angulos_rayos = angulos_todos[::PASO_RAYOS] #--> Ángulo de cada rayo que usamos, con [::PASO_RAYOS] NOS QUEDAMOS UN 1 DE CADA 10

    distancias_reales = np.minimum(np.array(laser.values[::PASO_RAYOS]), RANGO_MAX) #--> Lo que mide el robot en esos rayos
    # --> Con np.minimum limitamos cualquier lectura al rango máximo, por si llega algún valor infinito


    errores = np.zeros(len(particulas)) #--> Array de errores

    #--Por cada partícula debemos comparar el láser real con el que mediría ella (el simulado) y sumamos las diferencias absolutas
    for particula in range(len(particulas)): 

        x, y, yaw = particulas[particula] #--> Pose de cada partícula

        #--Comprobar si la celda actual donde está la partícula está ocupada
        if not celda_libre(x, y):
            errores[particula] = ERROR_MAX #--> Damos a esa parícula el error por defecto de la celda ocupada
            continue

        #--Láser simulado de esa partícula: una distancia por cada rayo
        #--Creamos la lista de distancias que mediría esa partícula
        simuladas = np.zeros(len(angulos_rayos))

        #--Por cada ángulo de cada rayo vamos rellenando el array de las distancias simuladas de cada partícula
        for k in range(len(angulos_rayos)):
            simuladas[k] = distancia_rayo(x, y, yaw, angulos_rayos[k], RANGO_MAX)

        #--Rellenamos el array de errores de cada partícula
        #  --> DIFERENCIA absoluta media entre REAL y SIMULADO
        errores[particula] = np.mean(np.abs(distancias_reales - simuladas))
        #--> np.mean(np.abs(...)): es la diferencia media por rayo, en metros

     
    #--CONVERTIR LOS ERRORES PESOS (error bajo = peso alto) y normalizar
    pesos = np.exp(-(errores - errores.min()) / ESCALA)
    #--> Restar el mínimo evita que todos los pesos salgan 0 si todos los errores son grandes. Después se normalizan para que sumen 1
    #--> np.exp() calcula la función exponencial de todos los elementos del arreglo
    pesos = pesos / np.sum(pesos)


    #--------------ESTIMACIÓN DE LA POSICIÓN---------------------

    mejor = particulas[np.argmax(pesos)] #--> Coger la partícula de mayor pesos

    #--Distancia y diferencia de ángulo de todas respecto a la mejor
    distancias = np.hypot(particulas[:, 0] - mejor[0], particulas[:, 1] - mejor[1])
    dif_angulos = np.abs(normalizar(particulas[:, 2] - mejor[2]))

    #--Vecinas: las que están cerca y miran parecido (incluye la mejor)
    vecinas = (distancias < 0.5) & (dif_angulos < np.radians(30))

    w = pesos[vecinas] / np.sum(pesos[vecinas])


    #--Definir coordeandas y ángulo de la pose estimada del robot

    x_est = np.sum(w * particulas[vecinas, 0])
    y_est = np.sum(w * particulas[vecinas, 1])

    #--El ángulo se promedia con senos y cosenos
    ang_est = np.arctan2(np.sum(w * np.sin(particulas[vecinas, 2])),
                         np.sum(w * np.cos(particulas[vecinas, 2])))



    #-------------------REMUESTREO + parte adaptativa-----------------------

    n_particulas = len(particulas) #--> Número de partículas que hay ahora mismo

    elegir = np.zeros(N_MAX) #--> Array con un valor por cada hueco de la nube nueva, y cada valor se usa para elegir qué partícula de la nube actual ocupa ese hueco (para llenar la nube nueva)

    elegidas = [] #--> Lista de partículas elegidas

    #--Definiremos un número aleatorio entre 0 y 1 para que el resultado dependa de los pesos y no de una posición fija de las partículas
    salida = np.random.uniform(0, 1)

    #--Recorrer las partículas que tenemos ahora
    for k in range(N_MAX):
        elegir[k] = (k + salida) / N_MAX  #--> n puntos a la misma distancia

    #--Calculamos la acumulación del peso de las partículas
    acumulado = np.cumsum(pesos) #--> Devuelve un nuevo array donde cada posición guarda la suma de todos los elementos anteriores más el actual 
    acumulado[-1] = 1.0 #--> Evita que el redondeo deje fuera a la última marca

    #--Recorremos las partículas escogidas en la nueva nube
    for punto in elegir:
        for k in range(n_particulas):
            #--Si el valor de esa partícula es mayor que el del punto es que tiene probabilidad más alta, es una elegida
            if acumulado[k] >= punto:
                elegidas.append(k) #--> Forma parte de la nueva nube
                break


    #--PARTE ADAPTATIVA

    casillas_vistas = set() #--> Para guardar solo las casillas nuevas
    recogidas = [] #--> Para guardar todas incluso las repetidas


    np.random.shuffle(elegidas) #--> Barajar las partículas elegidas y que sean aleatorias

    for i in elegidas:
        x, y, angle = particulas[i]

        #--En qué casilla cae esta partícula
        casilla = (int(np.floor(x / DIM_POS)),
                   int(np.floor(y / DIM_POS)),
                   int(np.floor(angle / DIM_ANG)))

        #--Guardamos la cailla de esa partícula y su índice
        casillas_vistas.add(casilla)
        recogidas.append(i)

        #--Cuántas partículas hacen falta de momento
        necesarias = max(N_MIN, len(casillas_vistas) * POR_CASILLA)

        #--Si el número de partículas supera al de las necesarias es que se a no hace falta coger más, nos salimos del bucle
        if len(recogidas) >= necesarias:
            break


    nubeNueva = np.zeros((len(recogidas), 3)) #--> Matriz que representa la NUBE donde GUARDAMOS LOS ÍNDICES DE LAS PARTÍCULAS (con x, y, angle) QUE ENTRARÁN EN LA NUBE NUEVA EN FUNCIÓN DE SI TIENEN PESO ALTO (alta probabilidad)


    #--Recorrer las partículas para convertir esos índices en partículas de verdad
    for i in range(len(recogidas)):

        j = recogidas[i] #--> Índice de la partícula antigua que ocupa el hueco j
        #--> Se usan las recogidas (repetidas) porque si una partícula tiene mucho peso, la ruleta la elige varias veces, y así la nube se concentra en las zonas probables

        #--Definir cada coordenada y el ángulo, montar (x, y, angle) para cada partícula
        #--Le añadimos a nuestras partículas originales un ruido de remuestreo
        nubeNueva[i, 0] = particulas[j, 0] + np.random.normal(0, SIGMA_POS_REMUESTREO)

        nubeNueva[i, 1] = particulas[j, 1] + np.random.normal(0, SIGMA_POS_REMUESTREO)

        nubeNueva[i, 2] = normalizar(particulas[j, 2] + np.random.normal(0, SIGMA_ANG_REMUESTREO))


    particulas = nubeNueva #--> Actualizamos la lista antigua de partículas a la nueva


    #--------------------VISUALIZACIÓN---------------------

    WebGUI.showParticles(particulas.tolist()) #--> Muestra la nube de partículas en la interfaz


   
   #-------------------MOVIMIENTO DEL ROBOT----------------------

    mover(laser) #--> Llamar a función correspondiente con los datos del laser del robot




# PRÁCTICA 6: Localización de un robot con algoritmo MonteCarlo adaptativo

## OBJETIVO DE LA PRÁCTICA

El objetivo de este ejercicio es desarrollar un algoritmo de localización basado en el filtro de partículas utilizando el láser del robot. Tenemos un robot dentro de un entorno cuyo mapa ya conocemos, lo que no sabemos es donde está el robot, el algoritmo de Montecarlo adaptativo, concetamente **Montecarlo Laser Loc**, debe estimar estimar su posición y orientación (x, y, θ) en cada instante usando solo el láser y la odometría. La estimación se compara con la posición real que da el simulador, así que la visualización nos dice si lo hacemos bien.

## DETALLES DEL ALGORITMO

El filtro de partículas representará la incertidumbre con una **nube de hipótesis donde cada partícula será la posible posición del robot**. Si la nube se concentra alrededor de la posición real, el algoritmo funciona.

Este algoritmo es adaptativo porque a diferencia del MonteCarlo básico, en vez de usar siempre el mismo número de partículas, lo ajustamos según la incertidumbre:
 - Al principio, cuando no sabemos dónde está, necesitamos muchas partículas para cubrir todo el mapa.  
 - Cuando la nube converge, necesitamos pocas partículas, lo que ahorra cómputo y permite ir en tiempo real.  
 - Si la incertidumbre vuelve a crecer (el robot se pierde), el número debe aumentar de nuevo.

<img width="560" height="420" alt="montecarloLaserLoc" src="https://github.com/user-attachments/assets/2377078e-54c5-4ee2-99d9-a4ac2c774207" />  

Observamos que si la nube de partículas se concentra en una zona en concreto, esa zona tiene bastante más probabilidad de ser en la que se encuentra el robot.


## PARTES DEL CÓDIGO


### • FUERA DEL BUCLE PRINCIPAL ...

Aparte de las constantes, debemos **cargar el mapa e inicializar las partículas** (crear una nube inicial de partículas, una hipótesis antes de usar ningún sensor).  
Cada pixel en el mapa tiene un valor en función de si la casilla está ocupada o no (0 - 1, siendo 0 una casilla ocupada, y 1 una libre). 

Para crear la nube inicial de partículas (por ejemplo de 400 para empezar), debemos llenar una matriz 400X3, donde esas 3 columnas representan las coordenadas de la casilla (libre) y el ángulo, la dirección hacia la que apunta el robot --> **(x, y, angle)**.  
También debemos pasar las coordenadas de cada casilla de pixel a metros. 

Por otro lado, guardaremos la posición inicial del robot, la anterior para actualizarla más tarde (necesario para la odometría) y definiremos la resulución.

Respecto a las funciones externas, usamos cuatro principales:

**--> Para NORMALIZAR EL ÁNGULO.**

**--> Para calcular si una posición del mapa es una CELDA LIBRE.**

**--> Para calcular la DISTANCIA que recorre un RAYO desde la partícula hasta chocar con algo.**

**--> Para MOVER EL COCHE** (utilizaremos una máquina de estados como en la práctica 1).


### • DENTRO DEL BUCLE PRINCIPAL ...

### 1- LEER SENSORES

Simplemente guardamos el laser del robot y la posición respecto desde donde arrancó (sus coordenadas y su orientación).

### 2- PREDICCIÓN, ODOMETRÍA (actualizar movimiento)

Debemos calcular el movimiento aproximado que realiza el robot, tenemos que mover la nube de partículas hacia donde se estima que se encuentra.  
Primero hallaremos la diferencia entre la pose actual y la anterior, para **calcular la distancia que el robot ha hecho**, aunque no sepamos donde estaba antes ni donde está ahora. Esa misma diferencia debemos aplicarla a cada partícula de la matriz para que se mueva exactamente lo mismo que el robot; teniendo en cuenta la distancia recorrida, la dirección a la que apunta antes de moverse y la orientación final que tenga. 

Después de este paso, la nube se mueve con el robot, pero no sabe si se está acercando o alejando de la realidad.

<img width="390" height="217" alt="odometriaSinCorrelacion" src="https://github.com/user-attachments/assets/a46c285d-6643-4948-a481-2c5fe8340511" />

Observamos la nube de partículas inicial (con aprox 400), pero se sale del mapa.


### 3- CORRECCIÓN

En este paso, cada partícula se pregunta: "si el robot estuviera aquí, ¿qué mediría el láser?".  
Se calcula trazando rayos sobre el mapa desde la pose de la partícula y **se compara con la medida real**.

Debemos ponerle **PESO a cada partícula en función de donde es más probable que se encuentre el robot**, convertiremos el error de cada partícula en un número que sea alto si encaja bien y bajo si encaja mal.

### 4- REMUESTREO + ajuste adaptativo

Con los pesos ya calculados, generamos un conjunto nuevo de partículas escogiendo las antiguas en proporción a su peso, y a cada copia le añadimos un poco de ruido para que no queden idénticas.

Después, en la **parte adaptativa**, decidimos cuántas partículas conservar según la incertidumbre: necesitamos tener más partículas al principio, cuando la nube esté dispersa (porque así hay más probabilidades de encontrar antes al robot) y menos partículas cuando esté concentrada (porque ya lo hemos encontrado), siempre entre N_MIN y N_MAX.

### 5- ESTIMACIÓN DE LA POSICIÓN

Debemos resumir el conjunto de partículas más probables de la nube, en una sola pose posible, que será la estimación de la posición del robot.

### 6- VISUALIZACIÓN EN LA INTERFAZ

Simplemente añadimos el comando necesario para que se pueda ver la nube de partículas en el mapa de la interfaz.


## PROBLEMAS ENCONTRADOS
(Los vídeos están grabados y editados a cámara rápida para mejorar su visualización).

He tenido problemas en todo momento con la visualización y la velocidad de las partículas ya que se salen del mapa y avanzan de forma irregular o con mucho lag.  
Resolví más o menos el problema del lag haciendo algunos ajustes con los parámetros (aumentamos la resolución y bajamos los pasos de rayo).

https://github.com/user-attachments/assets/73cfae48-bf21-44ea-adfa-d002e0e7cc17

observamos que la nube de partículas tiene mucho lag y no consigue concentrar en condiciones el robot, aunque a veces se posiciona sobre él.

Por otro lado, también tras pasado un periodo de tiempo me salta un warning y la nube de partículas se acumula en un punto aleatorio de la habitación, pero no sé como arreglarlo.


## VIDEOS

https://github.com/user-attachments/assets/893190f9-6563-41b8-b527-740759a97723

En este vídeo hemos conseguido mejorar bastante el lag y trata de estimar la posición del coche, aunque no lo consigue con exactitud, pero se aproxima a él en ocasiones.


https://github.com/user-attachments/assets/42a50b45-2a41-4aa9-aeb2-86d4ffc1ccaf

Un conjunto pequeño de partículas de la nube trata de seguir al coche o posicionarse en él, pero la nube entera no llega a concentrarse.


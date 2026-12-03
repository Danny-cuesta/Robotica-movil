# PRÁCTICA 5: Robot que construye un mapa en un almacén industrial

## OBJETIVO DE LA PRÁCTICA

El objetivo de esta práctica es desarrollar un algoritmo de navegación que permita a un robot explorar de forma autónoma un entorno de almacén mientras genera un mapa 2D preciso del entorno utilizando datos de sensores LIDAR.

## DESCRIPCIÓN DEL ALGORITMO

**1-** Al empezar, el mapa está todo en gris (no sabes nada). El robot solo "ve" lo que tiene a su alrededor.  
**2-** El láser lanza muchos rayos en abanico y mide la distancia a lo que hay en cada dirección.  
**3-** Cada lectura actualiza el mapa: las casillas por las que pasa el rayo se vuelven más "libres" y la casilla donde choca se vuelve más "ocupada".  
**4-** El robot se mueve y vuelve a medir desde otro sitio. Así ve zonas nuevas y también confirma las que ya había visto.  
**5-** Se repite este proceso muchas veces y el mapa se va completando. 


<img width="672" height="294" alt="upscalemedia-transformed" src="https://github.com/user-attachments/assets/b4a9ce7e-947c-4358-9f0e-e0bf0a993edd" />  

Poco a poco va descubriendo más del mapa a medida que va detectando por los sensores del láser.


## DETALLES DEL CÓDIGO

### FUNCIONES AUXILIARES
**-Función que calcula la REGLA DE BAYES (aplicada a este caso):**  
Partimos de **P(A|B) = P(B|A) · P(A) / P(B)**, siendo:  
· P(A) (prior)       --->    Lo que se creía de la casilla antes de la lectura.  
· P(A|B) (posterior) ---> 	 Lo que se cree después de la lectura.  
· B (la evidencia)   --->    La lectura del láser.  

Al principio P(B) lo desconocemos, pero se puede calcular con la probabilidad total --> P(B) = P(B|A)·P(A)  +  P(B|¬A)·P(¬A)
P(B|A)·P(A): Probabilidad de que la casilla esté ocupada y el láser dé esa lectura.  
P(B|¬A)·P(¬A): Probabilidad de que la casilla esté libre y el láser dé esa lectura.  

Ahora sustituimos esa expresión en la regla general --> **P(A|B) = P(B|A) · P(A)  /  P(B|A)·P(A) + P(B|¬A)·P(¬A)**.
 

**-Función que CALCULA LAS CASILLAS QUE ATRAVIESAN EL RAYO**
El rayo sale del robot y termina en el punto donde chocó. Para marcar como libre todo lo que hay entre medias, necesitamos la lista de casillas por las que pasa, ese es el objetivo de esta función.
 

**-Función que COMPRUEBA SI LA CASILLA POR LA QUE VA A PASAR EL ROBOT ESTÁ DENTRO DEL MAPA**


### 1- INICIALIZACIÓN

Primero definimos parámetros necesarios:  
**-Probabilidad por defecto que tiene una casilla en ser ocupada y en estar libre.  
-Los límites de dichas probabilidades (no son totalmente seguras).  
-El alcance máximo del laser.  
-Las dimensiones del mapa.**

Después también creamos un mapa vacío con, por defecto, el 50% de probabilidad en todas las casillas, y lo iremos rellenando poco a poco.

### 2- TOMA DE DATOS

Ahora leeremos los valores del láser del robot y los guardaremos en una variable y de ahí obtenermos las distancias, el número de distancias y los ángulos. También tenemos que tener en cuenta la pose del robot (con HAL.getOdom()) que pide al robot dónde está y hacia dónde mira en ese momento.

### 3- ACTUALIZACIÓN DEL MAPA

Después **recorremos cada rayo del láser para averiguar hacia dónde apunta, calcular dónde choca y marcar en el mapa lo que hay por el camino** para luego calcular su probabilidad e ir actualizándola con Bayes en función de si la casilla está ocupada o no.

### 4- EXPLORACIÓN Y MOVIMIENTO

Para que el robot se mueva primero recorremos cada rayo de nuevo y normalizamos los ángulos, depués vamos a guardar los rayos que marquen el *frente del robot*, es decir, los rayos que van justo para a delante, para luego comprobar si hay algún obstáculo a menos de 1 metro, en ese caso girar, en caso contario, seguir recto.

### 5- VISUALIZACIÓN 

Debemos convertir el mapa de probabilidades en un mapa en blanco y negro (0: negro y 255: blanco, contando valores intermedios), para poder monstrarlo por pantalla.


## VIDEOS

*Todos los videos están a cámara rápida para facilitar la visualización.*

Probamos inicialmente con el mundo simple:

https://github.com/user-attachments/assets/fce5c577-acaa-4bcd-bf77-27b2b619eb7a

En esta prueba vemos algunas complicaciones, el robot al principio se mueve continuamente para alante y para atrás, por lo que no es un movimiento aleatorio como tal. Por otro lado, no realiza un escaneo limpio, pero detecta los bordes de la sala.


Ahora probamos en el mundo *Wharehouse Low noise*, en distintas partes de la sala:


https://github.com/user-attachments/assets/d0e5e9ea-ef2c-4cf1-afed-55e75513436d


https://github.com/user-attachments/assets/1cf20d4e-9bdd-4136-97da-4ec2f4411301

Como en el primero, en este video podemos ver que detecta los muros y los obstáculos en negro y las casillas por las que va pasando en blanco/gris.

Por lo general, cuando lleva ya un tiempo explorando y escaneando, se queda pillado, por ello a veces hemos tenido que trasladarlo para ayudarlo a salir.


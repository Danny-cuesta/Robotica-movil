# PRÁCTICA 6: Localización de un robot con algoritmo MonteCarlo adaptativo

## OBJETIVO DE LA PRÁCTICA

El objetivo de este ejercicio es desarrollar un algoritmo de localización basado en el filtro de partículas utilizando el láser del robot. Tenemos un robot dentro de un entorno cuyo mapa ya conocemos, lo que no sabemos es donde está el robot, el algoritmo de Montecarlo adaptativo, concetamente Montecarlo Laser Loc, debe estimar estimar su posición y orientación (x, y, θ) en cada instante usando solo el láser y la odometría. La estimación se compara con la posición real que da el simulador, así que la visualización nos dice si lo hacemos bien.

## DETALLES DEL ALGORITMO

El filtro de partículas representará la incertidumbre con una nube de hipótesis, las partículas, **cada partícula será la posible posición del robot**. Si la nube se concentra alrededor de la posición real, el algoritmo funciona.

Este algoritmo es adaptativo porque a diferencia del MonteCarlo básico, en vez de usar siempre el mismo número de partículas, lo ajustamos según la incertidumbre.  
 - Al principio, cuando no sabemos dónde está, necesitamos muchas partículas para cubrir todo el mapa.  
 - Cuando la nube converge, necesitamos pocas partículas, lo que ahorra cómputo y permite ir en tiempo real.  
 - Si la incertidumbre vuelve a crecer (el robot se pierde), el número debe aumentar de nuevo.  


## PARTES DEL CÓDIGO

### 1- INICIALIZACIÓN 

### 2- PREDICCIÓN

### 3- CORRECCIÓN

### 4- REMUESTREO

### 5- ESTIMACIÓN DE LA POSICIÓN


## PROBLEMAS ENCONTRADOS


## VIDEOS


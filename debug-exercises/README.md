# Debug: Ejercicio de análisis de código y debug funcional
En este ejercicio no hace falta implementar la solución. Se quiere evaluar cómo razonas, tu capacidad para hacer un análisis de un código complejo, y hasta qué punto eres capaz de detectar el problema.

Razona tu respuesta, y si no consigues detectar la raíz del problema no pasa nada, escribe tu razonamiento hasta donde hayas llegado.

Te proporcionamos 2 clases (**./clases**) que son parte de un motor de cálculo que, entre otras cosas, permite agregar datos en función de árboles de "perímetros".

Los valores se representan como la conjunción de 3 dimensiones:
- **Periodo**: Es la dimensión temporal del dato. Ej. Trimestre 1, Semestre 2, etc. (Pista, no es relevante para este caso).
- **Perímetro**: Dimensión que permite definir una estructura organizativa en árbol, o en modo matricial, modo tags. Aunque para el propósito de este ejercicio es indiferente, puedes quedarte solo con el modo árbol si eso te es de ayuda. El problema no está en si los perímetros están en modo árbol o no.
- **Indicador**: El indicador simplemente identifica el **“qué”** es ese valor, número de empleados, Residuos generados en toneladas de CO2, etc., y permite que su valor sea el resultado de un cálculo (p. ej. `Indicator_3 = Indicator_2 - Indicator_1`, aunque esto no es relevante para este caso).

Un cliente reporta que sus cálculos funcionan correctamente cuando los datos están configurados para que se agreguen en modo **UpPerimeters** (agregar los valores de perímetros hijos hacia arriba) pero que fallan cuando lo cambia al modo de agregación **UpBoth** (agrega tanto por árbol de periodos, como por el árbol de perímetros, al mismo tiempo).

### ¿Cuál crees que es la raíz del problema?

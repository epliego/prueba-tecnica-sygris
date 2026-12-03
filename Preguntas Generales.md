# Pregunta 1 - Planificación de una funcionalidad nueva  - Programar reportes PDF automáticos por email.

## Contexto

Un cliente te pide una nueva funcionalidad para su plataforma: quiere que los usuarios puedan programar reportes PDF automáticos por email cada semana, con datos personalizados según su perfil.

## Ejercicio

Describe los pasos que seguirías para diseñar e implementar esta funcionalidad desde cero.

Incluye:

- Qué preguntas harías al cliente antes de empezar
- Qué decisiones técnicas evaluarías (lenguaje, herramientas, estructura)
- Cómo lo dividirías en tareas para el equipo
- Cómo asegurarías su correcto funcionamiento en producción

## Respuesta

La planificación de la funcionalidad de reportes en PDF y que sean enviados por email, lo aboradaría de la siguiente forma:
1. **Preguntas al cliente**: 
   - Lo primero sería preguntar la información que debe tener ese reporte, ya que supongo que no es un reporte que el usuario quiera, por ejemplo, supongamos que en este caso es un reporte de ventas que hizo durante la semana o un período determinado, a efectos de performance de la consulta, sugeriría un período de no más de tres meses, ya que, por experiencia, un período mayor a esos 3 meses, la consulta sería muy pesada para procesarla por la base de datos
   - Luego de saber el tipo de reporte, preguntaría que información debe contener ese reporte, esto es para saber de que tablas y campos de la base de datos debo tocar para sacar la consulta sql, en el caso que el usuario pueda seleccionar la información a mostrar en una tabla, surgen la siguientes preguntas
   - Qué campos puede seleccionar el usuario?, en la pantalla, se le deberá presentar un select con los campos que pueda mostrar en la tabla?, hay campos fijos que siempre deben mostrarse?, se mostrará el monto total de lo vendido en la semana o el período seleccionado?
   - Cómo se debe presentar la información en el reporte?, preguntaría si tienen un formato de ese reporte de ventas que estén utilizando actualmente de forma manual, para poder automatizar el reporte bajo ese formato, también revisaría el formato para ver si se puede mejorar y proponer el añadir información relevante o quitar lo que no es relevante, la finalidad de esto es no solo automatizar lo que existe, sino mejorarlo
   - Luego que usuarios son los que tendrán el permiso para generar el reporte, existirán usuarios que solo podrán verlo por pantalla (tipo datatable con un filtro para campos que quieran filtrar información), y no generar el .pdf?
   - Por último, aclararía si el usuario tendrá la potestad de programar el día y hora  en la que le debe llegar el correo con el reporte, además de preguntar si el mensaje por correo debe tener una plantilla para el mensaje, con el logotipo de la compañía o algo así o si solo es el mensaje con el texto de aquí tienes el reporte solicitado
2. **Decisiones técnicas**:
   - Una vez que tenga las respuestas a las preguntas anteriores, evaluaría el lenguaje de programación, sin embargo, esto también depende mucho de si ya la compañía tiene su sistema, lenguaje seleccionado y framework seleccionado y se debe hacer lo solicitado siguiendo los lineamientos de programción de la compañía. Por ejemplo, si la compañía tiene su sistema en PHP con Laravel, entonces pudiera hacerlo en Laravel, ya que ese framework tiene la capacidad de generar reportes en pdf, enviar correos y también programar crons o scheduler para que se ejecuten cada cierto tiempo y evaluar en la base de datos cuando el usuario configuró que se le envíe el reporte. En base de datos, colocaría una tabla con la fecha y hora que el usuario seleccionó para que le llegue su informe. En el caso de no haber un framework seleccionado o si lo está y yo tengo la libertad de elegir, evaluaría el hacer un proyecto en Node.js con NestJS, ya que al ser asíncrono, me permite ejecutar varias tareas al mismo tiempo, en NestJS solo haría el scheduler para generar el pdf y enviarlo por correo, si el sistema está en Laravel, las pantallas se hacen en Laravel
   - Al hacer que el envío del reporte por correo sea con un cron que revise la tabla de configuración de los usuarios, me permite que si ocurre un error al generar y enviar el correo al usuario, la solicitud del usuario no la marco como enviada en base de datos, sino que el cron vuelve a correr y ve esa data y vuelve a intentar hasta ser exitoso, si ocurre un fallo, podré ver en los logs que ocurrió para corregirlo rápidamente y que cuando el cron vuelva a correr, le llegue el correo al usuario con la información
3. **División de tareas**:
   - Una vez que tenga claro el diseño de la funcionalidad, dividiría las tareas en:
     - Crear la tabla en base de datos para almacenar la configuración del usuario (persona backend o de base de datos)
     - Crear la pantalla para que el usuario pueda seleccionar los campos que quiere ver en el reporte, el período de tiempo y la fecha y hora en la que quiere recibir el correo con el reporte (persona frontend)
     - Crear la función que genere el reporte en pdf con los campos seleccionados por el usuario y el período de tiempo seleccionado (persona backend)
     - Crear la función que envíe el correo al usuario con el reporte adjunto (persona backend)
     - Crear el cron o scheduler que revise la tabla de configuración de los usuarios y ejecute las funciones anteriores según la fecha y hora seleccionada por cada usuario (persona backend)
3. **Asegurar el correcto funcionamiento en producción**:
   - Lo primero sería realizar pruebas a nivel de mi ordenador local (máquina local), para asegurarme que todo lo solicitado funciona correctamente
   - Luego, la funcionalidad la subo a un entorno de pruebas (QA) o pre-producción, donde la persona encargada de probar, revisará y aprobará que todo esté bien o si se debe añadir o quitar algo que se vió y no se había contemplado ni en el diseño ni el cliente lo había solicitado
   - Finalmente, una vez que todo esté probado y funcionando correctamente, desplegaría la funcionalidad en producción y monitorearía su funcionamiento para asegurarme de que los usuarios reciben los reportes correctamente y sin problemas


# Pregunta 2 - Migración de base de datos en entorno crítico

## Contexto

Tu equipo debe migrar la base de datos de una aplicación en producción de MySQL a MariaDB. El sistema tiene alta disponibilidad y está operativo 24/7, con usuarios activos en tiempo real. Cualquier corte puede tener impacto comercial.

## Ejercicio

Explica cómo planificarías esta migración paso a paso.

Incluye:

 - Qué comprobaciones harías antes de migrar (compatibilidad, dependencias, rendimiento)
 - Cómo garantizarías integridad de datos y cero pérdida
 - Cómo ejecutarías la migración con mínima o nula interrupción
 - Qué pruebas y planes de reversión implementarías

## Respuesta

Para planificar la migración de MySQL a MariaDB en un entorno crítico, seguiría los siguientes pasos:
1. **Comprobaciones antes de migrar**:
   - Verificar la compatibilidad entre MySQL y MariaDB, asegurándome de que las versiones sean compatibles y que las características utilizadas en MySQL estén soportadas en MariaDB. Para esto, simularía el ambiente en mi máquina local para comprobar que todo funcione a nivel de base de datos, de forma correcta. Por experiencia, hasta el momento no he tenido problemas de compatibilidad entre ambas, ya que por ejemplo, en EndemolShine Boomdog, el servidor trabaja con MySQL y en mi máquina local tengo MariaDB, para esto lo que yo recomiendo, es trabajar con queries sql, lenguaje que es entendido por ambos y además tener en las tablas tengan el tipo InnoDB, ya que es el motor de base de datos más estable y confiable para ambos motores de base de datos y los campos UTF8, ya que es el tipo de campo que soporta ambos motores de base de datos y además soporta todos los caracteres especiales, como tildes, ñ, etc
   - Revisar las dependencias de la aplicación para asegurarme de que no haya librerías o funciones específicas de MySQL que puedan causar problemas en MariaDB
   - Realizar un inventario completo con ingeniería reversa para tener un diagrama relacional y un diccionario de datos de todas las tablas, índices, procedimientos almacenados y triggers para asegurarme de que todo esté documentado y listo para la migración
2. **Garantizar integridad de datos y cero pérdida**:
   - Realizar un respaldo completo de la base de datos MySQL antes de la migración, incluyendo todos los datos, esquemas y configuraciones, por consola con el comando mysqldump que es soportado por ambos, así se me facilita el colocar la estructura y la data en la nueva base de datos de MariaDB
   - Configurar un entorno de prueba donde pueda restaurar el respaldo en MariaDB y realizar pruebas de integridad y consistencia de los datos antes de la migración final
3. **Ejecutar la migración con mínima o nula interrupción**:
   - Planificar la migración durante un período de baja actividad, si es posible, para minimizar el impacto en los usuarios
   - Utilizaría la migración nativa que tienen ambos motores de base de datos, ya que es la más confiable y segura, para esto, primero haría un respaldo de la base de datos MySQL y luego restauraría ese respaldo en MariaDB, para esto, como mencioné anteriormente, usaría el comando mysqldump que es soportado por ambos motores de base de datos
4. **Pruebas y planes de reversión**:
   - Realizar pruebas exhaustivas en el entorno de prueba para asegurarme de que la aplicación funcione correctamente con MariaDB, incluyendo pruebas de rendimiento, consultas y transacciones, antes de realizar la migración en producción de la base de datos
   - Establecer un plan de reversión claro, que incluya la restauración del respaldo de MySQL en caso de que se presenten problemas durante o después de la migración. Poder apuntar rápidamente la aplicación a la base de datos de MySQL
   - Monitorear el rendimiento y la estabilidad de la aplicación después de la migración, asegurándome de que los usuarios no experimenten interrupciones y que los datos se mantengan íntegros y consistentes, revisión de logs constantemente

-----------------------------------------------------
### Pregunta 1: Limpieza de duplicados y diseño de la tabla
-----------------------------------------------------
Dada la siguiente tabla:

```sql
CREATE TABLE `IMPUTACION` (
  `ID` bigint(20) unsigned NOT NULL AUTO_INCREMENT,
  `Codigo_empleado` bigint(20) unsigned DEFAULT NULL,
  `Actividad` bigint(20) unsigned DEFAULT,
  `Horas` decimal(50,14) DEFAULT NULL,
  `Shared_id` varchar(128) NOT NULL,
  PRIMARY KEY (`ID`),
  KEY `Codigo_empleado_index` (`Codigo_empleado`),
  KEY `Actividad_index` (`Actividad`),
  KEY `Shared_id_index` (`Shared_id`),
  KEY `Emp_act_index` (`Codigo_empleado`, `Actividad`),
  KEY `Emp_act_qc_index` (`Codigo_empleado`, `Actividad`, `Quincena`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
```

En el hipotético caso de tener una aplicación que trata datos relativos a empleados.
Teniendo en cuenta lo siguiente:

- La app se integra con otra app externa que gestiona la imputación de horas de
esos empleados.
- A través de una api recibe los datos de las imputaciones de los empleados.
- La tabla de imputación contiene los datos de las horas que han invertido los
empleados en las distintas actividades / proyectos / tareas de la empresa.
- A través de la api llegan importaciones masivas de datos, tanto añadidos como
actualizaciones, y los sistemas no comparten los mismos IDs (para la tabla de
imputaciones) por lo que cuando se diseñó la integración se decidió usar un código
generado de hasta 128 caracteres que es único y corresponde al empleado, fecha y
actividad. **Este campo sería Shared_id en la tabla anteriormente descrita.**
- Cuando se reciben datos se buscan los Shared_id y los registros que ya existen
son actualizados mientras que el resto son añadidos.

Teniendo esto en mente, un día se descubre que hay un error en el código que se
encarga de la inserción / actualización de datos. Este error está provocando que
haya registros duplicados con el mismo Shared_id en la tabla de imputación,
incluso algunos casos en los que el número de horas no coincide. El error es
subsanado a nivel código pero ahora tenemos que limpiar la tabla de imputación en
la base de datos. Para ello es necesario tener en cuenta que debemos
borrar los duplicados dejando solo el último registro, el cual se supone que contiene
los datos válidos.

Explica cómo lo resolverías y aporta el SQL necesario. Adicionalmente,
¿crees que la tabla tiene algún error de diseño? De ser así, ¿cómo la mejorarías?

## Respuesta

Lo primero que haría, sería en la base de datos de producción colocar el campo Shared_id como UNIQUE, ya que antes de tumbar la aplicación para no dejar que ingrese más data a la base de datos, prefiero que la aplicación siga arriba y si falla una inserción y un usuario lo ve, prefiero eso que le falle un momento a unos pocos usuarios que el sistema esté caído y se pierdan ventas, solo con colocar el UNIQUE al Shared_id, estaría parando la raíz del fallo. Por otra parte, considero que en el código de la aplicación, se debería ejecutar una validación de no permitir registros duplicados en ese campo, mientras en paralelo se revisa la tabla y se hacen los siguientes ajustes:
1. Hacer un backup de la tabla o la base de datos para montarla en una máquina local
2. El script, tiene un fallo en el campo Actividad, debería decir NULL después de DEFAULT
3. Colocaría campos de auditoría, como insert_date tipo timestamp DEFAULT CURRENT_TIMESTAMP, insert_by tipo int(11) DEFAULT 1 usuario que hizo la inserción, update_date tipo timestamp DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP, update_by tipo int(11) DEFAULT NULL usuario que hizo la actualización del registro tipo int(11). Esto lo acostumbro a hacer en todas las tablas de base de datos, además de añadir al script una descripción a cada campo y tabla para dejar documentado para que es cada campo y cada tabla, me parece muy importante al momento de hacer ingeniería reversa para sacar un diagrama relacional con su diccionario de datos
4. Ahora los ajustes a la tabla, revisaría el backup para detectar los registros duplicados y dejaría aquellos con el ID más alto, ya que el último registro con el Shared_id considero que es el correcto porque es el último que el usuario regitró, para este caso, existen otros casos que se tendría que evaluar si conviene dejar el último ID. El campo de Horas y Fecha los eliminaría, ya que al tener el campo de auditoría insert_date como timestamp ya pudiera saber la fecha y hora del registro, a menos que en la aplicación exista que el usuario configura una fecha y hora para este registro que creo que no es el caso. El índice de Shared_id se elimina al pasar a UNIQUE. Los campos de auditoría del punto 3. UNIQUE para Codigo_empleado, ya que creo que dos empleados tampoco pueden tener el mismo código sustituyendo el índice para ese campo
5. Una vez corregido a nivel de código, la validación propuesta y la tabla, esta nueva tabla con la data depurada y la estructura corregida, se suben a un ambiente de QA para una revisión y validación rápida y si todo ok, se envía a producción los ajustes y se monitorean los logs de la aplicación para ver si todo va bien

### SQL ajustado
```sql
CREATE TABLE IMPUTACION (
 ID BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT 'Unique Identifier',
 Shared_id VARCHAR(128) CHARACTER SET ascii COLLATE ascii_bin NOT NULL COMMENT 'Unique Shared Identifier',
 Codigo_empleado BIGINT UNSIGNED NOT NULL COMMENT 'Unique employee code',
 Actividad BIGINT UNSIGNED NOT NULL COMMENT 'Employee activity',
 Insert_date timestamp NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'Insert Date',
 Insert_by int(11) NOT NULL DEFAULT '1' COMMENT 'User that inserted the registry',
 Update_date timestamp NULL DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP COMMENT 'Update Date',
 Update_by int(11) DEFAULT NULL COMMENT 'User that updated the registry',
 PRIMARY KEY (ID),
 UNIQUE KEY uq_shared_id (Shared_id),
 UNIQUE KEY uq_employee_id (Codigo_empleado),
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb3_spanish_ci COMMENT='Imputation Table';
```


-----------------------------------------------------
### Pregunta 2: Optimización de una consulta
-----------------------------------------------------
Dada la siguiente consulta

```sql
SELECT
    distinct(`TABLE_B`.`field_4780`)  AS  `country`,
    `TABLE_A`.`field_4302`  AS `entity_name`,
    ( Round(Sum(`TABLE_C`.`field_3877`), 0) ) AS `amount`,
    ( Round(Sum(`TABLE_C`.`field_3881`), 0) ) AS `budget_deviation_amount`,
    ( Round(Sum(`TABLE_C`.`field_3878`), 0) ) AS `budget_amount`,
	`TABLE_E`.`TEXT_FIELD_E` AS `Description`
FROM  `TABLE_C`
    INNER JOIN `TABLE_F` ON `TABLE_C`.`field_3874` = `TABLE_F`.`id`
    INNER JOIN `TABLE_D` ON `TABLE_C`.`field_3873` = `TABLE_D`.`id`
    INNER JOIN `TABLE_E` ON `TABLE_F`.`id` = `TABLE_E`.`field_4024`
    LEFT JOIN `TABLE_G` ON (
        `TABLE_E`.`field_4033` = `TABLE_G`.`id` AND
        `TABLE_E`.`field_4034` = `TABLE_G`.`field_4015` AND
        `TABLE_E`.`TEXT_FIELD_E` = `TABLE_G`.`TEXT_FIELD_G`
    )
    INNER JOIN `TABLE_H` ON `TABLE_D`.`id` = `TABLE_H`.`field_4785`
    INNER JOIN `TABLE_A` ON `TABLE_D`.`id` = `TABLE_A`.`field_4052`
    INNER JOIN `TABLE_B` ON `TABLE_H`.`field_4786` = `TABLE_B`.`id`
WHERE
    (
        UPPER(`TABLE_A`.`field_4302`) = 'ENTITY' OR
        `TABLE_B`.`field_4302` like 'SECONDARY%'
    ) AND
    `TABLE_A`.`field_4307` = 1
GROUP  BY
    `TABLE_E`.`field_4033`,
	`TABLE_G`.`field_4019`
ORDER  BY `TABLE_A`.`field_4302` ASC
LIMIT  1000;
```

Describe brevemente cómo optimizarías la consulta, qué cosas consideras que
deberían cambiarse y qué índices añadirías a las tablas que intervienen en la
misma (si consideras que habría que añadir alguno).

## Respuesta

A continuación, detallo paso a paso qué haría para optimizar dicha consulta:
1. **Conocer más a profundidad la Base de Datos:** apenas tengo la consulta a la base de datos, no conozco la estructura de las tablas, no conozco la aplicación, no conozco la lógica de negocio, no tengo idea de la cantidad de usuarios que utilizarían la aplicación. Por lo que dar una respuesta 100% acertada es bastante complicado. Por eso lo primero que haría es conocer más a detalle lo anterior para de esa forma poder optimizar la consulta en el caso que la misma sea cierto que tarda mucho tiempo en ejecutarse
2. **Utilizar IA para consultar:** en este caso al no tener la información anterior, le pedí a Claude que me generara una base de datos ficticia (la cual se puede ver en [test_opt.zip](../test_opt.zip)), para poder analizar la consulta con el comando EXPLAIN. Eso me permitió ver cuales campos requerían índices, ya que los JOINS a determinadas tablas, las estaba consultando completas, como se puede ver en la imagen a continuación:
 ![Screenshot From 2026-12-03 19-55-02.png](../Screenshot%20From%202026-12-03%2019-55-02.png) Como se puede, la TABLA A, C y E, escanea la tabla completa, un find all, se debería añadir índices ahí, la columna type indica un ALL. Otra cosa que pude notar, es que el DISTINCT allí no lo veo bien, se debería arreglar el GROUP BY que contiene agrupamientos que no aparecen en los campos del SELECT, eso se debe corregir y homologar, ya que el GROUP BY es para campos que están en el SELECT, además de eliminar ese DISTINCT que allí está
3. **Probar en máquina local:** si tengo la aplicación con la base de datos, primero probar en la base de datos cuanto tiempo tarda en ejecutarse el query corregido, luego ejecutar el reporte en la aplicación y medir el tiempo de respeusta

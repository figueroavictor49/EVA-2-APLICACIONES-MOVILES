# Pauta de pruebas funcionales

| ID | Prueba | Resultado esperado |
|---|---|---|
| P01 | Registrar usuario válido | Cuenta creada |
| P02 | Registrar usuario repetido | API informa usuario existente |
| P03 | Iniciar sesión | Se entrega token |
| P04 | Consultar API sin token | HTTP 401 |
| P05 | Consultar sensores autenticado | JSON con temperatura, humedad y suelo |
| P06 | Humedad del suelo menor a 30 % en AUTO | Bomba simulada REGANDO |
| P07 | Cambiar a MANUAL encendido | Configuración compartida queda encendida |
| P08 | Cambiar a MANUAL apagado | Configuración compartida queda apagada |
| P09 | Consultar desde el segundo teléfono | Ambos teléfonos ven estado compartido |
| P10 | Consultar historial | Se muestran lecturas y eventos guardados |

Las lecturas aleatorias pueden no caer bajo 30 % en cada consulta. La regla automática se aplica sobre el valor de humedad generado en esa consulta.

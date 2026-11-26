package cl.inacap.invernaderoiot

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.*
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL

// CAMBIAR por la IPv4 real del PC que ejecuta el servidor, manteniendo la barra final.
private const val SERVER_URL = "http://192.168.1.100:8000/"

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { GreenhouseApp() } }
    }
}

private fun request(path: String, method: String = "GET", body: JSONObject? = null, token: String? = null): JSONObject {
    val connection = (URL(SERVER_URL + path).openConnection() as HttpURLConnection)
    connection.requestMethod = method
    connection.connectTimeout = 5000
    connection.readTimeout = 5000
    connection.setRequestProperty("Accept", "application/json")
    if (body != null) {
        connection.doOutput = true
        connection.setRequestProperty("Content-Type", "application/json")
    }
    if (token != null) connection.setRequestProperty("Authorization", "Bearer $token")
    try {
        if (body != null) connection.outputStream.use { it.write(body.toString().toByteArray()) }
        val stream = if (connection.responseCode in 200..299) connection.inputStream else connection.errorStream
        val text = stream.bufferedReader().use { it.readText() }
        if (connection.responseCode !in 200..299) throw Exception(JSONObject(text).optString("detail", "Error HTTP"))
        return if (text.startsWith("{")) JSONObject(text) else JSONObject()
    } finally { connection.disconnect() }
}

@Composable
private fun GreenhouseApp() {
    val scope = rememberCoroutineScope()
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var token by remember { mutableStateOf<String?>(null) }
    var status by remember { mutableStateOf("Ingresa para conectarte al invernadero") }
    var data by remember { mutableStateOf<JSONObject?>(null) }
    var history by remember { mutableStateOf("Aún no hay historial consultado") }
    var busy by remember { mutableStateOf(false) }

    fun runTask(action: suspend () -> Unit) {
        scope.launch {
            busy = true
            try { action() } catch (e: Exception) { status = e.message ?: "Error de conexión" }
            finally { busy = false }
        }
    }

    Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Text("INVERNADERO IoT", style = MaterialTheme.typography.headlineMedium)
        Text("Monitoreo y control demostrativo", style = MaterialTheme.typography.bodyMedium)
        if (token == null) {
            OutlinedTextField(username, { username = it }, label = { Text("Usuario") }, modifier = Modifier.fillMaxWidth())
            OutlinedTextField(password, { password = it }, label = { Text("Contraseña (mín. 8)") }, modifier = Modifier.fillMaxWidth())
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !busy, onClick = {
                    runTask {
                        withContext(Dispatchers.IO) {
                            request("auth/register", "POST", JSONObject().put("username", username).put("password", password))
                        }
                        status = "Cuenta creada. Ahora inicia sesión."
                    }
                }) { Text("Registrarse") }
                Button(enabled = !busy, onClick = {
                    runTask {
                        val result = withContext(Dispatchers.IO) {
                            request("auth/login", "POST", JSONObject().put("username", username).put("password", password))
                        }
                        token = result.getString("access_token")
                        status = "Sesión iniciada como $username"
                    }
                }) { Text("Ingresar") }
            }
        } else {
            Text("Sesión activa: $username")
            Button(enabled = !busy, onClick = {
                runTask {
                    val result = withContext(Dispatchers.IO) { request("api/state", token = token) }
                    data = result
                    status = "Datos actualizados · ${if (result.optBoolean("simulated")) "SIMULADOS" else "reales"}"
                }
            }, modifier = Modifier.fillMaxWidth()) { Text("Actualizar sensores") }

            data?.let { d ->
                Metric("Temperatura", "${d.optDouble("temperature")} °C")
                Metric("Humedad ambiental", "${d.optDouble("air_humidity")} %")
                Metric("Humedad del suelo", "${d.optDouble("soil_humidity")} %")
                Metric("Estado de bomba", d.optString("pump_status"))
                Text("Modo: ${d.optString("mode")} · Umbral automático: ${d.optDouble("threshold")} %")
            } ?: Text("Presiona Actualizar sensores para obtener las lecturas.")

            Text("Control de riego", style = MaterialTheme.typography.titleLarge)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Button(enabled = !busy, onClick = {
                    runTask {
                        withContext(Dispatchers.IO) { request("api/irrigation", "POST", JSONObject().put("mode", "AUTO"), token) }
                        status = "Modo automático activado"
                    }
                }) { Text("Automático") }
                Button(enabled = !busy, onClick = {
                    runTask {
                        withContext(Dispatchers.IO) { request("api/irrigation", "POST", JSONObject().put("mode", "MANUAL").put("on", true), token) }
                        status = "Riego manual encendido"
                    }
                }) { Text("Encender") }
                Button(enabled = !busy, onClick = {
                    runTask {
                        withContext(Dispatchers.IO) { request("api/irrigation", "POST", JSONObject().put("mode", "MANUAL").put("on", false), token) }
                        status = "Riego manual apagado"
                    }
                }) { Text("Apagar") }
            }
            OutlinedButton(enabled = !busy, onClick = {
                runTask {
                    val result = withContext(Dispatchers.IO) { request("api/history?limit=15", token = token) }
                    history = (0 until result.length()).joinToString("\n") { i ->
                        val item = result.getJSONObject(i)
                        "${item.optString("created_at").take(19)} | ${item.optString("event_type")} | suelo ${item.optDouble("soil_humidity")}% | ${item.optString("mode")}"
                    }.ifBlank { "Sin registros" }
                    status = "Historial actualizado"
                }
            }) { Text("Consultar historial") }
            Text(history, style = MaterialTheme.typography.bodySmall)
            TextButton(onClick = { token = null; data = null; password = ""; status = "Sesión cerrada" }) { Text("Cerrar sesión") }
        }
        if (busy) LinearProgressIndicator(Modifier.fillMaxWidth())
        Text(status, color = MaterialTheme.colorScheme.primary)
        Text("Aviso: esta versión utiliza sensores y ESP32 simulados.", style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun Metric(label: String, value: String) {
    Card(Modifier.fillMaxWidth()) {
        Column(Modifier.padding(16.dp)) {
            Text(label, style = MaterialTheme.typography.labelLarge)
            Text(value, style = MaterialTheme.typography.headlineSmall)
        }
    }
}

package my.sop.signal

import java.net.HttpURLConnection
import java.net.URL

object Api {
    /** GET dengan header X-API-Key. Dipanggil dari thread latar sahaja. */
    fun get(base: String, key: String, path: String): String {
        val conn = URL(base.trimEnd('/') + path).openConnection() as HttpURLConnection
        conn.connectTimeout = 8000
        conn.readTimeout = 8000
        conn.setRequestProperty("X-API-Key", key)
        return try {
            if (conn.responseCode != 200) throw RuntimeException("HTTP ${conn.responseCode}")
            conn.inputStream.bufferedReader().use { it.readText() }
        } finally {
            conn.disconnect()
        }
    }
}

package my.sop.signal

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import org.json.JSONArray
import org.json.JSONObject
import kotlin.concurrent.thread

class MainActivity : AppCompatActivity() {

    private lateinit var urlInput: EditText
    private lateinit var keyInput: EditText
    private lateinit var output: TextView

    private val askNotif = registerForActivityResult(ActivityResultContracts.RequestPermission()) {
        startPolling()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        urlInput = findViewById(R.id.urlInput)
        keyInput = findViewById(R.id.keyInput)
        output = findViewById(R.id.output)

        val prefs = getSharedPreferences("cfg", Context.MODE_PRIVATE)
        urlInput.setText(prefs.getString("url", "http://192.168.1.10:8765"))
        keyInput.setText(prefs.getString("key", ""))

        findViewById<Button>(R.id.startBtn).setOnClickListener {
            saveSettings()
            if (Build.VERSION.SDK_INT >= 33 &&
                ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED
            ) {
                askNotif.launch(Manifest.permission.POST_NOTIFICATIONS)
            } else {
                startPolling()
            }
        }
        findViewById<Button>(R.id.stopBtn).setOnClickListener {
            stopService(Intent(this, PollService::class.java))
            output.text = "Dihentikan."
        }
        findViewById<Button>(R.id.refreshBtn).setOnClickListener {
            saveSettings()
            refresh()
        }
    }

    private fun saveSettings() {
        getSharedPreferences("cfg", Context.MODE_PRIVATE).edit()
            .putString("url", urlInput.text.toString().trim())
            .putString("key", keyInput.text.toString().trim())
            .apply()
    }

    private fun startPolling() {
        ContextCompat.startForegroundService(this, Intent(this, PollService::class.java))
        output.text = "Pemantauan dimulakan. Notifikasi akan keluar bila ada isyarat."
    }

    private fun refresh() {
        val base = urlInput.text.toString().trim()
        val key = keyInput.text.toString().trim()
        output.text = "Memuat..."
        thread {
            val text = try {
                val status = JSONObject(Api.get(base, key, "/status"))
                val sigs = JSONArray(Api.get(base, key, "/signals?since=0"))
                buildString {
                    append("Semakan terakhir: ").append(status.optString("last_check", "-")).append("\n\n")
                    val syms = status.optJSONObject("symbols")
                    syms?.keys()?.forEach { name ->
                        val s = syms.getJSONObject(name)
                        append(name).append("  arah: ").append(s.optString("arah"))
                            .append("  langkah lulus: ").append(s.optInt("langkah_lulus")).append("/5\n")
                        if (!s.isNull("berhenti_di")) append("  berhenti: ").append(s.getString("berhenti_di")).append("\n")
                        append("\n")
                    }
                    append("Isyarat terkini:\n")
                    if (sigs.length() == 0) append("(belum ada)\n")
                    for (i in sigs.length() - 1 downTo maxOf(0, sigs.length() - 10)) {
                        val g = sigs.getJSONObject(i)
                        append("\n").append(g.getString("time")).append("\n")
                        append(g.getString("symbol")).append(" ").append(g.getString("direction"))
                            .append("  Entry ").append(g.getString("entry")).append("\n")
                        append("SL ").append(g.getString("sl")).append("  TP ").append(g.getString("tp")).append("\n")
                    }
                }
            } catch (e: Exception) {
                "Gagal sambung: ${e.message}\nSemak alamat, API Key, Wi-Fi sama dengan PC, dan enjin Python sedang berjalan."
            }
            runOnUiThread { output.text = text }
        }
    }
}

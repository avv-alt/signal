package my.sop.signal

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import org.json.JSONArray

class PollService : Service() {

    @Volatile private var running = false
    private var worker: Thread? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        createChannels()
        val ongoing: Notification = NotificationCompat.Builder(this, CH_STATUS)
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("S.O.P Signal")
            .setContentText("Memantau isyarat...")
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 34) {
            ServiceCompat.startForeground(this, 1, ongoing, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(1, ongoing)
        }

        if (!running) {
            running = true
            worker = Thread { loop() }.also { it.start() }
        }
        return START_STICKY
    }

    private fun loop() {
        val prefs = getSharedPreferences("cfg", Context.MODE_PRIVATE)
        val base = prefs.getString("url", "") ?: ""
        val key = prefs.getString("key", "") ?: ""
        var lastId = prefs.getInt("last_id", -1)

        while (running) {
            try {
                if (lastId < 0) {
                    // kali pertama: langkau isyarat lama, jangan banjirkan notifikasi
                    val all = JSONArray(Api.get(base, key, "/signals?since=0"))
                    lastId = if (all.length() > 0) all.getJSONObject(all.length() - 1).getInt("id") else 0
                    prefs.edit().putInt("last_id", lastId).apply()
                } else {
                    val arr = JSONArray(Api.get(base, key, "/signals?since=$lastId"))
                    for (i in 0 until arr.length()) {
                        val s = arr.getJSONObject(i)
                        notifySignal(s.getInt("id"), s.getString("symbol"), s.getString("direction"),
                            s.getString("entry"), s.getString("sl"), s.getString("tp"))
                        lastId = s.getInt("id")
                        prefs.edit().putInt("last_id", lastId).apply()
                    }
                }
            } catch (e: Exception) {
                // pelayan tidak dapat dicapai: cuba lagi
            }
            try { Thread.sleep(5000) } catch (e: InterruptedException) { break }
        }
    }

    private fun notifySignal(id: Int, symbol: String, dir: String, entry: String, sl: String, tp: String) {
        val text = "Entry $entry | SL $sl | TP $tp"
        val n = NotificationCompat.Builder(this, CH_SIGNAL)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle("$dir $symbol")
            .setContentText(text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(text))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()
        (getSystemService(NOTIFICATION_SERVICE) as NotificationManager).notify(1000 + id, n)
    }

    private fun createChannels() {
        if (Build.VERSION.SDK_INT >= 26) {
            val nm = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
            nm.createNotificationChannel(NotificationChannel(CH_STATUS, "Status", NotificationManager.IMPORTANCE_LOW))
            nm.createNotificationChannel(NotificationChannel(CH_SIGNAL, "Isyarat", NotificationManager.IMPORTANCE_HIGH))
        }
    }

    override fun onDestroy() {
        running = false
        worker?.interrupt()
        super.onDestroy()
    }

    companion object {
        const val CH_STATUS = "status"
        const val CH_SIGNAL = "signal"
    }
}

package com.example.finshield

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.os.Build
import android.speech.tts.TextToSpeech
import android.util.Log
import androidx.core.app.NotificationCompat
import org.json.JSONObject
import java.util.*

object AlertManager {

    private const val CHANNEL_ID = "finshield_alerts"
    private const val TAG = "FinShield"
    private var tts: TextToSpeech? = null
    private var notifId = 0

    fun handleResponse(context: Context, response: String, sender: String = "Unknown") {
        try {
            val json = JSONObject(response)
            val prediction = json.getString("prediction")
            val alert = if (json.isNull("alert")) null else json.getString("alert")
            val scamScore = json.optDouble("scam_score", 0.0)

            Log.d(TAG, "Prediction: $prediction | Score: $scamScore | Sender: $sender")

            when (prediction) {
                "scam" -> {
                    val msg = "Warning! Scam message from $sender. Do not click any links."
                    showNotification(context, "🚨 Scam Detected", alert ?: msg, high = true)
                    speakAlert(context, msg)
                }
                "cautious" -> {
                    val msg = "Suspicious message from $sender. Verify before acting."
                    showNotification(context, "⚠️ Suspicious Message", alert ?: msg, high = false)
                }
                // "safe" — silent, no alert
            }
        } catch (e: Exception) {
            Log.e(TAG, "Failed to parse response: ${e.message}")
        }
    }

    private fun showNotification(context: Context, title: String, body: String, high: Boolean) {
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val importance = if (high)
                NotificationManager.IMPORTANCE_HIGH
            else
                NotificationManager.IMPORTANCE_DEFAULT

            val channel = NotificationChannel(CHANNEL_ID, "FinShield Alerts", importance)
            manager.createNotificationChannel(channel)
        }

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(if (high) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .setAutoCancel(true)
            .build()

        manager.notify(notifId++, notification)
    }

    private fun speakAlert(context: Context, text: String) {
        tts = TextToSpeech(context) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts?.language = Locale.US
                tts?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "finshield_tts")
            }
        }
    }
}

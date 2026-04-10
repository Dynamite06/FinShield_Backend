package com.example.finshield

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.telephony.SmsMessage
import android.util.Log
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.IOException

class SMSReceiver : BroadcastReceiver() {

    companion object {
        // Replace with your backend IP when testing on device
        const val BACKEND_URL = "http://192.168.1.5:8000/scan"
        const val TAG = "FinShield"
    }

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != "android.provider.Telephony.SMS_RECEIVED") return

        val bundle: Bundle = intent.extras ?: return
        val pdus = bundle.get("pdus") as? Array<*> ?: return

        for (pdu in pdus) {
            val sms = SmsMessage.createFromPdu(pdu as ByteArray)
            val message = sms.messageBody ?: continue
            val sender = sms.originatingAddress ?: "Unknown"
            Log.d(TAG, "SMS from $sender: $message")
            sendToBackend(context, message, sender)
        }
    }

    private fun sendToBackend(context: Context, message: String, sender: String) {
        val client = OkHttpClient()
        val payload = JSONObject().apply { put("text", message) }.toString()
        val body = payload.toRequestBody("application/json".toMediaTypeOrNull())

        val request = Request.Builder()
            .url(BACKEND_URL)
            .post(body)
            .build()

        client.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                Log.e(TAG, "Backend call failed: ${e.message}")
            }

            override fun onResponse(call: Call, response: Response) {
                val responseBody = response.body?.string() ?: return
                Log.d(TAG, "Response: $responseBody")
                AlertManager.handleResponse(context, responseBody, sender)
            }
        })
    }
}

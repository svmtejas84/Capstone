package app.fudgerouting.health

import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import androidx.activity.result.ActivityResult
import androidx.health.connect.client.HealthConnectClient
import androidx.health.connect.client.PermissionController
import androidx.health.connect.client.permission.HealthPermission
import androidx.health.connect.client.records.DistanceRecord
import androidx.health.connect.client.records.ExerciseRoute
import androidx.health.connect.client.records.ExerciseSessionRecord
import androidx.health.connect.client.records.HeartRateRecord
import androidx.health.connect.client.records.metadata.Device
import androidx.health.connect.client.records.metadata.Metadata
import androidx.health.connect.client.request.ReadRecordsRequest
import androidx.health.connect.client.time.TimeRangeFilter
import androidx.health.connect.client.units.Length
import com.getcapacitor.JSArray
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.ActivityCallback
import com.getcapacitor.annotation.CapacitorPlugin
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch
import java.time.Instant
import java.time.ZoneId

/**
 * Bridge to Health Connect, which is how Samsung Health exchanges data with other apps on
 * Galaxy phones (Samsung Health > Settings > Health Connect). Trips are written as exercise
 * sessions with their GPS route and distance; heart rate (for example from a Galaxy Watch)
 * is read back for the trip window.
 */
@CapacitorPlugin(name = "FudgeHealth")
class FudgeHealthPlugin : Plugin() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)

    private val permissions = setOf(
        HealthPermission.getWritePermission(ExerciseSessionRecord::class),
        HealthPermission.getWritePermission(DistanceRecord::class),
        HealthPermission.getReadPermission(HeartRateRecord::class),
        HealthPermission.PERMISSION_WRITE_EXERCISE_ROUTE,
    )

    private fun client(): HealthConnectClient? =
        if (HealthConnectClient.getSdkStatus(context) == HealthConnectClient.SDK_AVAILABLE)
            HealthConnectClient.getOrCreate(context) else null

    private fun isInstalled(pkg: String): Boolean = try {
        context.packageManager.getPackageInfo(pkg, 0); true
    } catch (_: PackageManager.NameNotFoundException) { false }

    @PluginMethod
    fun status(call: PluginCall) {
        val sdk = HealthConnectClient.getSdkStatus(context)
        val ret = JSObject()
        ret.put("healthConnect", when (sdk) {
            HealthConnectClient.SDK_AVAILABLE -> "available"
            HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED -> "update_required"
            else -> "unavailable"
        })
        ret.put("samsungHealthInstalled", isInstalled(SAMSUNG_HEALTH))
        ret.put("manufacturer", android.os.Build.MANUFACTURER)
        ret.put("model", android.os.Build.MODEL)
        val c = client()
        if (c == null) {
            ret.put("granted", JSArray())
            ret.put("allGranted", false)
            call.resolve(ret)
            return
        }
        scope.launch {
            try {
                val granted = c.permissionController.getGrantedPermissions()
                ret.put("granted", JSArray(granted.toList()))
                ret.put("allGranted", granted.containsAll(permissions))
                call.resolve(ret)
            } catch (e: Exception) {
                call.reject(e.message ?: "Health Connect error")
            }
        }
    }

    @PluginMethod
    fun requestHealthAccess(call: PluginCall) {
        if (client() == null) {
            call.reject("Health Connect is not available on this phone")
            return
        }
        val contract = PermissionController.createRequestPermissionResultContract()
        val intent = contract.createIntent(context, permissions)
        startActivityForResult(call, intent, "onPermissionResult")
    }

    @ActivityCallback
    private fun onPermissionResult(call: PluginCall?, result: ActivityResult) {
        if (call == null) return
        val contract = PermissionController.createRequestPermissionResultContract()
        val granted = contract.parseResult(result.resultCode, result.data)
        val ret = JSObject()
        ret.put("granted", JSArray(granted.toList()))
        ret.put("allGranted", granted.containsAll(permissions))
        call.resolve(ret)
    }

    @PluginMethod
    fun openSettings(call: PluginCall) {
        val intent = if (HealthConnectClient.getSdkStatus(context) == HealthConnectClient.SDK_UNAVAILABLE_PROVIDER_UPDATE_REQUIRED) {
            Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$HC_PROVIDER&url=healthconnect%3A%2F%2Fonboarding"))
        } else {
            Intent(HealthConnectClient.ACTION_HEALTH_CONNECT_SETTINGS)
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try {
            context.startActivity(intent)
            call.resolve()
        } catch (e: Exception) {
            call.reject("Could not open Health Connect: ${e.message}")
        }
    }

    @PluginMethod
    fun openSamsungHealth(call: PluginCall) {
        val intent = context.packageManager.getLaunchIntentForPackage(SAMSUNG_HEALTH)
            ?: Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=$SAMSUNG_HEALTH"))
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        try {
            context.startActivity(intent)
            call.resolve()
        } catch (e: Exception) {
            call.reject("Could not open Samsung Health: ${e.message}")
        }
    }

    /** Save a finished trip: { title, notes?, activity: walking|running|biking|other, start, end (ISO), distance_m, points: [{t, lat, lon, alt?, acc?}] } */
    @PluginMethod
    fun saveTrip(call: PluginCall) {
        val c = client() ?: return call.reject("Health Connect is not available on this phone")
        val start = Instant.parse(call.getString("start") ?: return call.reject("start is required"))
        val end = Instant.parse(call.getString("end") ?: return call.reject("end is required"))
        if (!end.isAfter(start)) return call.reject("end must be after start")
        val title = call.getString("title") ?: "Fudge Routing trip"
        val notes = call.getString("notes")
        val distance = call.getDouble("distance_m") ?: 0.0
        val type = when (call.getString("activity")) {
            "running" -> ExerciseSessionRecord.EXERCISE_TYPE_RUNNING
            "biking" -> ExerciseSessionRecord.EXERCISE_TYPE_BIKING
            "walking" -> ExerciseSessionRecord.EXERCISE_TYPE_WALKING
            else -> ExerciseSessionRecord.EXERCISE_TYPE_OTHER_WORKOUT
        }
        val pts = call.getArray("points") ?: JSArray()
        val locations = mutableListOf<ExerciseRoute.Location>()
        for (i in 0 until pts.length()) {
            val p = pts.getJSONObject(i)
            val t = Instant.parse(p.getString("t"))
            if (t.isBefore(start) || t.isAfter(end)) continue
            locations.add(
                ExerciseRoute.Location(
                    time = t,
                    latitude = p.getDouble("lat"),
                    longitude = p.getDouble("lon"),
                    horizontalAccuracy = if (p.has("acc")) Length.meters(p.getDouble("acc")) else null,
                    altitude = if (p.has("alt") && !p.isNull("alt")) Length.meters(p.getDouble("alt")) else null,
                )
            )
        }
        val zone = ZoneId.systemDefault().rules
        val device = Device(type = Device.TYPE_PHONE)
        val session = ExerciseSessionRecord(
            startTime = start,
            startZoneOffset = zone.getOffset(start),
            endTime = end,
            endZoneOffset = zone.getOffset(end),
            metadata = Metadata.activelyRecorded(device),
            exerciseType = type,
            title = title,
            notes = notes,
            exerciseRoute = if (locations.size >= 2) ExerciseRoute(locations.sortedBy { it.time }) else null,
        )
        val records = mutableListOf<androidx.health.connect.client.records.Record>(session)
        if (distance > 0) {
            records.add(
                DistanceRecord(
                    startTime = start,
                    startZoneOffset = zone.getOffset(start),
                    endTime = end,
                    endZoneOffset = zone.getOffset(end),
                    distance = Length.meters(distance),
                    metadata = Metadata.activelyRecorded(device),
                )
            )
        }
        scope.launch {
            try {
                val res = c.insertRecords(records)
                val ret = JSObject()
                ret.put("ids", JSArray(res.recordIdsList))
                ret.put("routePoints", locations.size)
                call.resolve(ret)
            } catch (e: SecurityException) {
                call.reject("Permission missing: allow Fudge Routing in Health Connect first")
            } catch (e: Exception) {
                call.reject(e.message ?: "Could not save the trip")
            }
        }
    }

    /** Heart rate samples between start and end (ISO). Galaxy Watch readings arrive after Samsung Health syncs. */
    @PluginMethod
    fun readHeartRate(call: PluginCall) {
        val c = client() ?: return call.reject("Health Connect is not available on this phone")
        val start = Instant.parse(call.getString("start") ?: return call.reject("start is required"))
        val end = call.getString("end")?.let { Instant.parse(it) } ?: Instant.now()
        scope.launch {
            try {
                val resp = c.readRecords(ReadRecordsRequest(HeartRateRecord::class, TimeRangeFilter.between(start, end)))
                val out = JSArray()
                var latest: Long? = null
                var latestAt: Instant? = null
                for (rec in resp.records) {
                    for (s in rec.samples) {
                        val o = JSObject()
                        o.put("t", s.time.toString())
                        o.put("bpm", s.beatsPerMinute)
                        o.put("source", rec.metadata.dataOrigin.packageName)
                        out.put(o)
                        if (latestAt == null || s.time.isAfter(latestAt)) { latestAt = s.time; latest = s.beatsPerMinute }
                    }
                }
                val ret = JSObject()
                ret.put("samples", out)
                ret.put("latest", latest)
                ret.put("latestAt", latestAt?.toString())
                call.resolve(ret)
            } catch (e: SecurityException) {
                call.reject("Permission missing: allow heart rate for Fudge Routing in Health Connect")
            } catch (e: Exception) {
                call.reject(e.message ?: "Could not read heart rate")
            }
        }
    }

    companion object {
        const val SAMSUNG_HEALTH = "com.sec.android.app.shealth"
        const val HC_PROVIDER = "com.google.android.apps.healthdata"
    }
}

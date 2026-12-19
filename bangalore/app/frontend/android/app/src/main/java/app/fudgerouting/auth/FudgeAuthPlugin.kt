package app.fudgerouting.auth

import androidx.credentials.ClearCredentialStateRequest
import androidx.credentials.CredentialManager
import androidx.credentials.CustomCredential
import androidx.credentials.GetCredentialRequest
import androidx.credentials.exceptions.GetCredentialCancellationException
import androidx.credentials.exceptions.GetCredentialException
import androidx.credentials.exceptions.NoCredentialException
import com.getcapacitor.JSObject
import com.getcapacitor.Plugin
import com.getcapacitor.PluginCall
import com.getcapacitor.PluginMethod
import com.getcapacitor.annotation.CapacitorPlugin
import com.google.android.libraries.identity.googleid.GetSignInWithGoogleOption
import com.google.android.libraries.identity.googleid.GoogleIdTokenCredential
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

/**
 * "Sign in with Google" through Android's Credential Manager (Google blocks OAuth inside
 * WebViews). Returns a Google ID token for the backend's web client ID; the backend
 * verifies it. Google Cloud also needs an Android OAuth client for app.fudgerouting with
 * the SHA-1 of the key that signs the APK.
 */
@CapacitorPlugin(name = "FudgeAuth")
class FudgeAuthPlugin : Plugin() {

    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main)

    @PluginMethod
    fun signIn(call: PluginCall) {
        val serverClientId = call.getString("serverClientId")
        if (serverClientId.isNullOrBlank()) {
            call.reject("serverClientId is required")
            return
        }
        val option = GetSignInWithGoogleOption.Builder(serverClientId)
            .apply { call.getString("nonce")?.let { setNonce(it) } }
            .build()
        val request = GetCredentialRequest.Builder().addCredentialOption(option).build()
        val act = activity ?: return call.reject("No activity")
        scope.launch {
            try {
                val result = CredentialManager.create(act).getCredential(act, request)
                val cred = result.credential
                if (cred is CustomCredential && cred.type == GoogleIdTokenCredential.TYPE_GOOGLE_ID_TOKEN_CREDENTIAL) {
                    val g = GoogleIdTokenCredential.createFrom(cred.data)
                    val ret = JSObject()
                    ret.put("idToken", g.idToken)
                    ret.put("email", g.id)
                    ret.put("name", g.displayName)
                    ret.put("picture", g.profilePictureUri?.toString())
                    call.resolve(ret)
                } else {
                    call.reject("Unexpected credential type")
                }
            } catch (e: GetCredentialCancellationException) {
                call.reject("Sign-in cancelled", "CANCELLED")
            } catch (e: NoCredentialException) {
                call.reject("No Google account available. Add one in Android Settings > Accounts.", "NO_ACCOUNT")
            } catch (e: GetCredentialException) {
                call.reject("Google sign-in failed: ${e.message}. Check that the Android OAuth client in Google Cloud has package app.fudgerouting and this APK's SHA-1.", "FAILED")
            } catch (e: Exception) {
                call.reject(e.message ?: "Google sign-in failed", "FAILED")
            }
        }
    }

    @PluginMethod
    fun signOut(call: PluginCall) {
        val act = activity ?: return call.resolve()
        scope.launch {
            try {
                CredentialManager.create(act).clearCredentialState(ClearCredentialStateRequest())
            } catch (_: Exception) {
                // Nothing cached to clear is fine.
            }
            call.resolve()
        }
    }
}

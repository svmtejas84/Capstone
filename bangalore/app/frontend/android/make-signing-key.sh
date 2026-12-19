#!/usr/bin/env bash
# Creates the Fudge Routing release signing key, prints the SHA-1 that Google sign-in
# needs (Google Cloud > Credentials > Android OAuth client), and stores the key as the
# four GitHub Actions secrets the APK workflow reads. Run once, from anywhere:
#     bash bangalore/app/frontend/android/make-signing-key.sh
# Needs: keytool (comes with any JDK) and the GitHub CLI (gh), signed in to the repo.
set -euo pipefail
REPO="${REPO:-svmtejas84/Capstone}"
OUT="${OUT:-$HOME/.fudge-routing}"
mkdir -p "$OUT"
KS="$OUT/fudge-release.jks"
if [ -e "$KS" ]; then
  echo "Using the existing key at $KS (delete it to make a new one)."
  PW="$(cat "$OUT/keystore-password.txt")"
else
  PW="$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 32)"
  keytool -genkeypair -keystore "$KS" -alias fudge -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$PW" -keypass "$PW" -dname "CN=Fudge Routing, O=Capstone, C=IN" >/dev/null
  printf '%s' "$PW" > "$OUT/keystore-password.txt"
  chmod 600 "$KS" "$OUT/keystore-password.txt"
  echo "Created $KS (keep this folder backed up: updates must be signed with the same key)."
fi
echo
echo "SHA-1 for the Android OAuth client (package name: app.fudgerouting):"
keytool -list -v -keystore "$KS" -alias fudge -storepass "$PW" | awk '/SHA1:/{print "   " $2}'
echo
if command -v gh >/dev/null 2>&1; then
  base64 < "$KS" | tr -d '\n' | gh secret set FUDGE_KEYSTORE_BASE64 --repo "$REPO"
  printf '%s' "$PW" | gh secret set FUDGE_KEYSTORE_PASSWORD --repo "$REPO"
  printf '%s' "$PW" | gh secret set FUDGE_KEY_PASSWORD --repo "$REPO"
  printf '%s' "fudge" | gh secret set FUDGE_KEY_ALIAS --repo "$REPO"
  echo "Stored the four FUDGE_* secrets in $REPO. The next APK build is signed with this key."
else
  echo "GitHub CLI not found. Add these secrets by hand in GitHub > Settings > Secrets and variables > Actions:"
  echo "  FUDGE_KEYSTORE_BASE64 = output of: base64 < $KS | tr -d '\\n'"
  echo "  FUDGE_KEYSTORE_PASSWORD and FUDGE_KEY_PASSWORD = contents of $OUT/keystore-password.txt"
  echo "  FUDGE_KEY_ALIAS = fudge"
fi

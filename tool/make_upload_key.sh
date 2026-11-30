#!/bin/bash
# Creates the Google Play upload key for Yalla Book and the build's key.properties.
# You type the password here; it is written only to app/android/key.properties
# (ignored by git, readable only by you). Back up the .jks file and the password.
#
#   bash tool/make_upload_key.sh
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KEY="$HOME/keys/yallabook-upload.jks"
PROPS="$ROOT/app/android/key.properties"

if [ -e "$KEY" ]; then
  echo "An upload key already exists at $KEY. Nothing changed."
  exit 1
fi
mkdir -p "$HOME/keys"
chmod 700 "$HOME/keys"

while true; do
  read -r -s -p "Choose a password for the upload key (8+ characters): " P1; echo
  read -r -s -p "Type it again: " P2; echo
  if [ "$P1" != "$P2" ]; then echo "They don't match. Try again."; continue; fi
  if [ ${#P1} -lt 8 ]; then echo "Too short. Use at least 8 characters."; continue; fi
  break
done

export P1
keytool -genkeypair -noprompt -keystore "$KEY" -storetype PKCS12 -alias upload \
  -keyalg RSA -keysize 2048 -validity 10000 \
  -dname "CN=Yalla Book, O=Synapexa, C=DZ" \
  -storepass:env P1 -keypass:env P1
chmod 600 "$KEY"

umask 077
cat > "$PROPS" <<EOF
storePassword=$P1
keyPassword=$P1
keyAlias=upload
storeFile=$KEY
EOF
chmod 600 "$PROPS"
unset P1 P2

echo
echo "Done."
echo "  Upload key:  $KEY"
echo "  Settings:    $PROPS"
echo "Back up the key file and its password (for example in your password manager)."

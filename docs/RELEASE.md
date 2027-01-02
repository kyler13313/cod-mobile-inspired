# Making a release

The APKs built so far are signed with Android's well-known test key. They install on any phone, but no store takes them, and an app signed with one key cannot be updated by a build signed with another. So the real key should exist before the first public version.

## The key
Create it once, on your own computer, and keep two copies in different places. Whoever loses it can never update the app again; whoever finds it can publish in your name. It never goes into the repository.
```bash
keytool -genkeypair -v -keystore iron-vesper.keystore -alias vesper -keyalg RSA -keysize 4096 -validity 10000
```

## The build
```bash
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH=/path/to/iron-vesper.keystore
export GODOT_ANDROID_KEYSTORE_RELEASE_USER=vesper
export GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=…
godot --headless --path game --import
godot --headless --path game res://tests/run.tscn          # must end with "0 failed"
godot --headless --path game --export-release Android ../build/iron-vesper.apk
$ANDROID_HOME/build-tools/36.1.0/apksigner verify --verbose build/iron-vesper.apk
$ANDROID_HOME/build-tools/36.1.0/zipalign -c -P 16 4 build/iron-vesper.apk
```
Raise `version/code` in `game/export_presets.cfg` and `application/config/version` in `game/project.godot` for every build that leaves the house.

## Before a store takes it
- **Size.** Google Play wants an app bundle and limits the first download. A bundle needs Godot's Gradle build, which this project has avoided so far, and the levels as asset packs.
- **Age rating.** The questionnaire must mention shooting at people, blood on the infected, and playing with others.
- **Data form.** The app collects nothing by itself. An online server stores a random key, a name and progress. Say so once one is running.
- **Permissions.** Internet, network and Wi-Fi state, multicast (finding games nearby) and vibration. There is nothing to ask the player for.
- **Name.** Search for IRON VESPER in the trademark registers of the countries you publish in. Only web searches were done so far ([IDENTITY.md](IDENTITY.md)).

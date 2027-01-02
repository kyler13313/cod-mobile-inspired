# Making a release

## The APK on GitHub
GitHub keeps files for download under **Releases**. Put the APK there: a release has no limit on downloads.

The latest build also lies in `apk/`, stored with Git LFS, because a normal commit takes no file over 100 MB. Every new version there counts against the storage and monthly traffic that GitHub gives away for free, so replace it only for versions meant for players: copy the file to `apk/iron-vesper.apk`, then `git lfs install`, `git add`, commit and push as usual.

1. Open the repository, click **Releases**, then **Draft a new release** or the pencil next to an existing draft.
2. **Choose a tag**, type the version, for example `v0.3.1`, and click **Create new tag on publish**.
3. Drag `iron-vesper.apk` into the box that says *Attach binaries*, and wait until the bar is full.
4. Tick **Set as a pre-release** as long as nobody has tested the version on a phone, then **Publish release**.

## The test key
The APKs so far are signed with a test key that was made on the build machine. They install on any phone, but no store takes them.

Android only updates an installed app when the new APK carries **the same key**. The owner of this repository has the file `iron-vesper-test.keystore`. Before building an update, put it at `~/.android/debug.keystore`; with any other key players have to uninstall the game first and lose their progress. The file does not belong into the repository: whoever has it can build "updates" of the game.

A build with it that runs as fast as a store version:
```bash
export GODOT_ANDROID_KEYSTORE_RELEASE_PATH=~/.android/debug.keystore GODOT_ANDROID_KEYSTORE_RELEASE_USER=androiddebugkey GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD=android
godot --headless --path game --export-release Android ../build/iron-vesper.apk
```
For a store, and best before many people play, switch to a key of your own:

No key gets past Samsung's Auto Blocker: it asks which store an app comes from, not who signed it. Only the Play Store (its internal test track takes up to 100 invited people) or the Galaxy Store (closed beta) avoids it.

## A key of your own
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
- **Age rating.** The questionnaire must mention shooting at people, blood, and playing with others.
- **Data form.** The app collects nothing by itself. An online server stores a random key, a name and progress. Say so once one is running.
- **Permissions.** Internet, network and Wi-Fi state, multicast (finding games nearby) and vibration. There is nothing to ask the player for.
- **Name.** Search for IRON VESPER in the trademark registers of the countries you publish in. Only web searches were done so far ([IDENTITY.md](IDENTITY.md)).

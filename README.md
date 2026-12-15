# 🎵 Music & Media Storage Repository

Official media CDN, release asset storage, and workspace setup for the **Zune Music & Video Player** Android application.

---

## 📁 Recommended GitHub Repository Structure

To keep your media storage repository clean, organized, and easily maintainable, organize files into the following directory tree:

```
app-music-storage/
├── 📁 audio/                      # Audio Tracks organized by Artist
│   ├── 📁 biohazard/
│   │   ├── 📁 kill_or_be_killed/
│   │   └── 📁 uncivilization/
│   ├── 📁 danny_diablo/
│   │   └── 📁 dollerz_make_sense/
│   ├── 📁 hatebreed/
│   │   └── 📁 fatal_paradox/
│   ├── 📁 korn/
│   │   └── 📁 follow_the_leader/
│   ├── 📁 morgan_wallen/
│   │   └── 📁 one_thing_at_a_time/
│   └── 📁 nofx/
│       └── 📁 the_decline/
├── 📁 video/                      # Videos & Live Concerts
│   ├── hatebreed_live_dominance.mp4
│   ├── mudvayne_making_of_dig.webm
│   ├── constantine_movie.mp4
│   └── blender_samples/
├── 📁 artwork/                    # High-Res Album Covers & Artwork
│   ├── biohazard_uncivilization.jpg
│   ├── danny_diablo.jpg
│   ├── hatebreed_fatal_paradox.jpg
│   ├── korn_follow_the_leader.jpg
│   ├── morgan_wallen_cover.jpg
│   └── nofx_the_decline.jpg
├── 📄 tracks.json                 # Remote Catalog Index
├── 📄 README.md                   # Repository Guide
├── ⚙️ setup_workspace.bat         # Windows Auto-Setup
└── ⚙️ setup_workspace.sh          # Linux/Mac Auto-Setup
```

> **Note:** The Zune Player app automatically scans subfolders recursively (`git/trees/main?recursive=1`), so any new MP3, M4A, or MP4 files added to subdirectories under `audio/` or `video/` will automatically appear in the app!

---

## App updates

The app checks GitHub Releases when it opens and downloads a newer APK. Android's installer then asks for confirmation; installation is not silent. The update containing this feature must first be installed manually.

For each app release:

1. Increase `versionCode` in `app/build.gradle.kts` and set `versionName` to a higher numeric version, such as `2.1`.
2. Build an APK signed with the same signing key as the installed app.
3. Publish a non-prerelease GitHub release tagged with the matching version (for example, `v2.1`) and attach exactly one APK.

The updater checks that the downloaded APK has the same package name, a version name matching the release tag, and a higher Android version code before opening the installer. Existing releases `v1.2` and `v1.3` contain APKs reporting Android version `1.0`, code `1`; they cannot serve as newer updates.

The version and build date shown in Settings are generated from the app version and build time during each build.

---

## ⚡ Quick Workspace Auto-Setup (For On-The-Go Coding)

Download and run one of these scripts on any fresh computer to automatically clone all your projects into your `AndroidStudioProjects` folder:

* 🪟 **Windows Script**: [`setup_workspace.bat`](https://raw.githubusercontent.com/korn9225-sketch/app-music-storage/main/setup_workspace.bat)
* 🐧 **Linux/Mac Script**: [`setup_workspace.sh`](https://raw.githubusercontent.com/korn9225-sketch/app-music-storage/main/setup_workspace.sh)

---

## 📂 Media Catalog & Playlists

### 🎤 **Danny Diablo** — *Dollerz Make Sense*
| # | Track Title | Format | Asset Link |
|---|-------------|--------|------------|
| 01 | Intro | MP3 | [Stream](https://github.com/user-attachments/files/31580932/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.02.Ill.Roc.Soldiers.ft.Stikman.mp3) |
| 02 | Ill Roc Soldiers ft. Stikman | MP3 | [Stream](https://github.com/user-attachments/files/31580932/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.02.Ill.Roc.Soldiers.ft.Stikman.mp3) |
| 03 | Stready Minds ft. Diggy Ill-Roc | MP3 | [Stream](https://github.com/user-attachments/files/31580933/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.03.Stready.Minds.ft.Diggy.Ill-Roc.mp3) |
| 04 | Grimey ft. Stikman | MP3 | [Stream](https://github.com/user-attachments/files/31580934/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.04.Grimey.ft.Stikman.mp3) |
| 05 | Smash Everything ft. Stikman | MP3 | [Stream](https://github.com/user-attachments/files/31580935/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.05.Smash.Everything.ft.Stikman.mp3) |
| 06 | Queens & Jersey ft. Stikman | MP3 | [Stream](https://github.com/user-attachments/files/31580925/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.06.Queens.Jersey.ft.Stikman.mp3) |
| 07 | Spit Fire ft. Diggy Ill-Roc, Wes Nihil & Tony Slippaz | MP3 | [Stream](https://github.com/user-attachments/files/31580926/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.07.Spit.Fire.ft.Diggy.Ill-Roc.Wes.Nihil.Tony.Slippaz.mp3) |
| 08 | Remember My Name ft. Christian Koresh & Diggy Ill-Roc | MP3 | [Stream](https://github.com/user-attachments/files/31580927/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.08.Remember.My.Name.ft.Christian.Koresh.Diggy.Ill-Roc.mp3) |
| 09 | The Foundation ft. Stikman | MP3 | [Stream](https://github.com/user-attachments/files/31580928/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.09.The.Foundation.ft.Stikman.mp3) |
| 10 | In the City ft. Joey D | MP3 | [Stream](https://github.com/user-attachments/files/31580929/Danny.Diablo.-.Dollerz.Make.Sense.Digital.Download.-.10.In.the.City.ft.Joey.D.mp3) |

---

### 🎸 **Korn** — *Follow the Leader*
* **Tracks**: 14 Songs (*"It's On", "Freak On a Leash", "Got the Life", "Dead Bodies Everywhere", "Children of the Korn", "B.B.K.", "Pretty", "All In the Family", "Reclaim My Place", "Justin", "Seed", "Cameltosis", "My Gift to You", "Earache My Eye"*)

---

### 🤠 **Morgan Wallen** — *One Thing At A Time*
* **Tracks**: 36 Songs (*"Born With A Beer In My Hand", "Last Night", "Everything I Love", "Man Made A Bar", "Devil Don't Know", "One Thing At A Time", "98 Braves", "Ain't That Some", "I Wrote The Book", "Tennessee Numbers", "Hope That's True", "Whiskey Friends", "Sunrise", "Keith Whitley", "In The Bible", "You Proof", "Thought You Should Know", "F150-50", "Neon Star", "I Deserve A Drink", "Wine Into Water", "Me + All Your Reasons", "Tennessee Fan", "Money On Me", "Thinkin' Bout Me", "Single Than She Was", "Days That End In Why", "Last Drive Down Main", "Me To Me", "Don't Think Jesus", "180 Lifestyle", "Had It", "Cowgirls", "Good Girl Gone Missin'", "Outlook", "Dying Man"*)

---

### 🤘 **Biohazard** — *Kill Or Be Killed* & *Uncivilization*
* **Tracks**: 27 Hardcore Metal Songs (*"World On Fire", "Never Forgive Never Forget", "Kill Or Be Killed", "Heads Kicked In", "Beaten Senseless", "Make My Stand", "Open Your Eyes", "Penalty", "Dead To Me", "Hallowed Ground", "Sellout", "Uncivilization", "Wide Awake", "Get Away", "Unified", "Gone", "Letter Go", "Last Man Standing", "Hffk", "Domination", "Trap", "Plastic", "Cross The Line", "A.T.F.", "Life Of My Own", "Sex And Violence"*)

---

### 👊 **Hatebreed** — *Fatal Paradox* & *Live Dominance*
* **Tracks**: *"Poison Planet (COC cover)"*, *"Live Dominance Full Concert"* (MP4 Video)

### 🤘 **Five Finger Death Punch** — *War Is The Answer (Limited Edition)*
* **Tracks**: 15 songs, including the bonus tracks *"Succubus"* and *"Undone"*
* **Note**: This repository contains the track listing only; the audio files remain on the local computer and are not hosted here.

---

### 🎸 **Saving October** — *Decades*
* **Tracks**: 11 songs, including *"D.E."*, *"Roger Rabbit What's Your Habit"*, *"Insomnia"*, *"Slurpee's"*, *"Trainwreck"*, *"C.A.D."*, *"Infamous"*, *"Striking And Artery"*, *"WRU Wearing That Stupid Mansuit"*, *"Kourtney Luv"*, and *"E.S."*
* **Audio**: Hosted in [`saving_october_decades/`](./saving_october_decades/)
* **Artwork**: [`cover.png`](./saving_october_decades/cover.png)

---

### 🎸 **NOFX** — *The Decline*
* **Tracks**: *"The Decline"* (18-minute Epic Punk Track)

---

### 🎬 **Video Media & Live Concerts**
* **Hatebreed**: *Live Dominance Full Concert* (MP4 Video)
* **Mudvayne**: *Making Of Dig* (WEBM Video)
* **Warner Bros**: *Constantine* (1080p Feature Film)
* **Blender Samples**: *Big Buck Bunny*, *Elephants Dream*, *Sintel*

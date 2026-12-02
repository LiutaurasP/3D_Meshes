# Working with Subdron's data

**Code goes to the data. Data never goes to the code.**

You have two user accounts on your computer:

| | Your usual account | The data account |
|---|---|---|
| What happens here | Writing code, Git, GitHub, coding agents | Running the app on the real scans |
| Real data | Never | Only here |
| Scans you work with | Made-up ones | Subdron's |
| GitHub and AI tools signed in | Yes | No |

The data account is closed to your usual account, so a program running there, a coding agent
included, cannot open the data.

> This setup is about keeping the **data** away from coding agents. It does not say whether using
> them on the code is allowed. For that, the project's agreements and the course rules count.

## Rules

1. Only team members who signed the project's agreement work with the data.
2. The data, and everything made from it, stays in the data folder of the data account: scans,
   `.subdron` projects, reports, exports, screenshots, notes with details.
3. No copies anywhere else: not your usual account, Downloads there, mail, cloud drives, group
   chats, shared folders or USB drives that stay plugged in.
4. Nothing from the data goes into an AI tool or an online service, viewers and converters included.
5. Nothing from the data goes on GitHub: no files, screenshots, file or scan names, coordinates,
   numbers or copied error messages, in commits, issues, pull requests or releases.
6. No coding agent in the data account. In your usual account, never give one administrator rights:
   no `sudo`, no "run as administrator", no admin password.
7. Do not pass on the data's download link.
8. If unsure whether something may be shared, do not share it.

## Set up once

### 1. Make the data account

**Mac:** System Settings > Users & Groups > Add User, type **Standard**, name `subdron`.
**Windows:** Settings > Accounts > Other users > Add account > without a Microsoft account, name
`subdron`, account type **Standard user**.

Log in to it. Skip Apple ID or Microsoft account, iCloud or OneDrive, optional analytics and the
assistant. Do not sign in to GitHub or any AI tool.

### 2. Get the app (in the data account)

You need Python 3.12 installed for all users (the python.org installer) and Git.
The commands below are typed in Terminal (Mac) or PowerShell (Windows).

**Mac** (the first `git` command may ask to install the Command Line Tools, with an admin password
typed into that macOS window only):

```bash
git clone https://github.com/LiutaurasP/3D_Meshes.git ~/Documents/3D_Meshes
```
```bash
bash ~/Documents/3D_Meshes/scripts/data_account_setup.sh
```

**Windows:**

```powershell
git clone https://github.com/LiutaurasP/3D_Meshes.git "$HOME\Documents\3D_Meshes"
```
```powershell
powershell -ExecutionPolicy Bypass -File "$HOME\Documents\3D_Meshes\scripts\data_account_setup.ps1"
```

The script installs the packages, makes the folder `Documents/Subdron data`, tells the app that
this is the data folder, switches off pushing from this account and puts a launcher on the Desktop.

### 3. Check that the data account is closed (in your usual account)

From your usual copy of the repository. Do this **before** any data goes in.

**Mac:** `bash scripts/check_isolation.sh subdron`

**Windows** (a normal window, not "as administrator"):
`powershell -ExecutionPolicy Bypass -File scripts\check_isolation.ps1 subdron`

It must say **OK**. On Windows, if Explorer ever offers to "Continue" into the other account's
folder, don't: that opens it to your account for good.

### 4. Switch on the data guard (in your usual account, once per copy of the repository)

```bash
git config core.hooksPath .githooks
```

It stops a commit or push that holds scans, projects, exports, pictures, documents or archives.

### 5. Add the data

In the data account, download it straight into `Documents/Subdron data`.
If it already reached your usual account, move it, empty the bin there, and tell the team.

## Using the app on real data

In the data account, start the app from the Desktop launcher. The bar at the bottom shows
**Data folder set**, and **Confidential data open** once you open a scan from it
(**File > Open from Data Folder**).

With a data folder set:
- the app's own copies (huge-scan cache, autosave, error log) are in `Subdron data/_sonar_studio`
- save windows start inside the data folder
- while its scans are open, projects, reports, exports, maps and screenshots can only be saved inside it

Subdron sent single scans, without a later scan of the same place. **File > Open One Scan and
Generate Scan B** makes the later scan from one of them, with planted changes, and Detect Changes
then says how many it found. A scan B made from their scan is their data too: it stays in the
data account like the scan itself. The results you pass on are only the counts ("found 7 of 9",
the table from **Test on many versions**), never pictures or positions.

Still in your hands: **Edit > Copy View as Image** puts the view on the clipboard, and the operating
system's own screenshots are saved where it likes. Keep both inside the data account.
If you share the computer's memory with a second logged-in account, log out of that one before
working on big scans.

## Coding with agents

In your usual account, as before. The file [AGENTS.md](../AGENTS.md) gives agents the rules
(tools that read `CLAUDE.md` get the same file). They are instructions, not a barrier: the
barrier is the separate account.

**When something goes wrong with the real data:**
1. Describe it in general words, if the rules allow even that: "a large text file froze the app",
   "it lined up in the wrong place".
2. Rebuild the problem with a made-up scan.
3. Fix it on the made-up scan, then try the fix in the data account.

Never paste what you see in the data account into an agent, an issue or the chat: no screenshots,
error text, file names or numbers.

## Getting a new version into the data account

**It is on GitHub (main):**
Mac `bash ~/Documents/3D_Meshes/scripts/data_account_update.sh`
Windows: `git -C "$HOME\Documents\3D_Meshes" checkout main`, then `git -C "$HOME\Documents\3D_Meshes" pull --ff-only`, then run the Windows setup script again
(it installs any new packages)

**It is not on GitHub yet (a local copy):** the code travels as one `.bundle` file. It holds code and
its history, no data (the data guard checks that before it is written).

1. In your usual account, on the branch you want to try (Mac, or Git Bash on Windows):
   `bash scripts/make_local_copy.sh /Users/Shared` (Windows: `/c/Users/Public`)
2. In the data account:
   Mac `bash ~/Documents/3D_Meshes/scripts/install_local_copy.sh /Users/Shared/<file>.bundle`
   Windows `powershell -ExecutionPolicy Bypass -File "$HOME\Documents\3D_Meshes\scripts\install_local_copy.ps1" C:\Users\Public\<file>.bundle`
3. Restart the app. To go back to GitHub's version, run the update command above.

Without GitHub at all, a first install is `git clone -b <branch> <file>.bundle <folder>`, then the
setup script.

The shared folder is only for code. **Never move data or results through it.** The code in a copy
runs right next to the data, so only install a file you got from a team member, of changes you know.

## What this does not protect against

- Someone with administrator rights, or a program you gave them to, can get into any account.
- Copies you made elsewhere. The check only looks at one folder.
- The data guard only looks at file names and sizes, and can be skipped. It cannot see data typed
  into code, an issue or a chat. The check on GitHub runs after a file has been uploaded.
- The app itself is not a vault: it keeps its copies in the right place, nothing is encrypted by
  it. Keep disk encryption on (FileVault, BitLocker) and encrypt backups that include the data account.
- The Windows scripts have not been tried on a real Windows machine yet.

## If something slipped

Tell the team at once, say what and where, and do not try to hide it by deleting quietly. A file
removed in a new commit is still in Git's history.

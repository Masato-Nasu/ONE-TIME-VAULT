# ONE-TIME VAULT

**One file. One key. Two locations.**

ONE-TIME VAULT is an experimental, offline desktop application that encrypts files and folders and stores the key material separately on a removable USB drive.

**Created by Masato Nasu — MASATO LAB.**

[Project website](https://masato-lab.pages.dev/tools/one-time-vault) · [MASATO LAB](https://masato-lab.pages.dev/)

> **Status: v0.1.13 security maintenance preview (release availability is shown on GitHub Releases).** Linux Mint has been used for hands-on testing. Windows and macOS Python launchers exist, but these platforms are not yet verified in real-world use. This is not an audited cryptographic product.

## Download v0.1.13

**[GitHub Releases — ONE-TIME VAULT downloads](https://github.com/Masato-Nasu/ONE-TIME-VAULT/releases)**

The v0.1.13 package is `ONE-TIME-VAULT-DESKTOP-v0.1.13.zip`. Download it from GitHub Releases together with its SHA-256 checksum. v0.1.12 remains available as a separate release.

The original v0.1.12 ZIP has SHA-256:
`b2b6f43fe18b60693bd2b5b3c70bdf42b2fac838479c29651228ffa542d620bc`.

There is no runnable web version of ONE-TIME VAULT: the project website introduces the desktop application. The app itself runs locally on your computer.

## Application screenshots

**English interface · v0.1.12 (Linux Mint)**

![ONE-TIME VAULT v0.1.12 English interface showing Encrypt, Decrypt, file/folder selection and language switch](docs/images/one-time-vault-v0.1.12-english.png)

**Japanese interface · v0.1.11 (Linux Mint)**

![ONE-TIME VAULT v0.1.11 Japanese interface](docs/images/one-time-vault-v0.1.11.png)

*Actual desktop screenshots. Version 0.1.12 supports switching between Japanese and English.*


## v0.1.13 security maintenance

Restoration authenticates the bytes actually used before publishing the restored file or folder. The encryption and key formats remain unchanged. Automated Linux tests include 128 MiB file and folder interoperability in both directions with v0.1.12. Physical USB, Windows and macOS testing remain unverified. This is not an independent cryptographic audit.

## Japanese / English interface (introduced in v0.1.12)

The application now has an **in-app 日本語 / EN language switch** at the top right. The chosen language is remembered between launches. Buttons, file/folder prompts, USB refresh messages, progress reporting, success/error dialogs, and system-tray menu items are localized.

The ciphertext and key formats are unchanged from v0.1.11; existing `.otv` and `.otk` files continue to work. The Japanese desktop output folders (`暗号化` and `復号`) are deliberately preserved for compatibility, even in the English UI.

**Linux Mint update:** Close the previous running instance completely, extract the v0.1.13 application package, then run `./install-desktop.sh` from the extracted `ONE-TIME-VAULT-DESKTOP` directory. No encryption keys or data need to be moved.

## The idea

Your encrypted files stay on your computer. Your keys stay on your USB.

1. **Choose a file or folder.** Nested folders are supported.
2. **Encrypt.** The application generates new key material using the operating system's cryptographically secure random source.
3. **Separate.** Encrypted data is saved in a folder on your desktop, while the matching key is written to the selected USB drive.
4. **Decrypt.** Insert the USB drive, choose an encrypted file, and restore it to the desktop. The app automatically searches for the matching key.

No account, server, or cloud upload is required.

## Highlights

- **Files and folders** — Encrypt directory trees, including nested and empty folders.
- **USB key separation** — Encrypted data and its matching key are stored in different places.
- **Automatic key discovery** — Matching keys are identified from internal metadata, not filenames. Both encrypted and key files can be renamed.
- **Recognizable filenames** — The encrypted file normally retains the original name with an `.otv` extension; key files receive random names.
- **Desktop workflow** — Encrypted and decrypted output are placed in separate desktop folders. Originals are not deleted.
- **Offline operation** — File and key data are processed locally.
- **Linux Mint integration** — Desktop application menu, optional system tray, autostart, and a dedicated app icon.
- **Large-file processing** — Streams data rather than loading entire files into memory. Actual performance depends on disk and USB write speeds.

## Install on Linux Mint

**Requirements:** Python 3, Tkinter (`python3-tk`), venv (`python3-venv`), and internet access during initial tray dependency installation.

After downloading the project's **v0.1.13 source package** and extracting it into a folder called `ONE-TIME-VAULT-DESKTOP` under Downloads:

```bash
cd "$(xdg-user-dir DOWNLOAD)/ONE-TIME-VAULT-DESKTOP"
./install-desktop.sh
```

The installer copies the application to `~/.local/share/one-time-vault/`, registers an application menu entry, and configures login autostart for the current user. It does not require root privileges. It installs `pystray` and `Pillow` into a dedicated virtual environment. System tray availability depends on the desktop environment (X11 recommended).

If Tkinter or venv is missing:

```bash
sudo apt install python3-tk python3-venv
```

The uninstall helper removes shortcuts and autostart configuration but intentionally leaves the application data and encrypted files in place.

### Run without installing

```bash
./start-linux.sh
```

On Windows and macOS, the project includes `start-windows.bat` and `start-mac.command` for a suitable Python installation. These are **not** tested native installers. Linux tray/autostart installation is Linux-specific.

## How the files are stored

| Location | Example |
| --- | --- |
| Desktop · Encrypted | `holiday-photos.otv` |
| USB drive | `d74f…e91.otk` |
| Desktop · Decrypted | `holiday-photos/` |

The app searches key files by internal identification and verification information, rather than their names. For reliability, maintain an independent, secure backup of keys.

## How encryption works

The application uses fresh key material generated with an **OS cryptographic random source**; an optional Linux hardware-random source can be mixed in. File data is combined with the keystream by XOR, and **HMAC-SHA256** authenticates the ciphertext and key material.

A new keystream is generated for each encryption. The key is approximately the size of the encrypted payload, so a 1 GB payload needs approximately 1 GB of key storage.

**Important distinction:** Although the project is inspired by one-time-pad encryption, it does **not** claim the information-theoretic security of a mathematically perfect one-time pad. The generated key bytes depend on computer random-number generators; their independence and true randomness cannot be proven in the way strict OTP security requires.

### Limitations and safety

- **Experimental software, not security-audited.** Do not rely on it as the only protection for irreplaceable or highly sensitive information.
- **Key loss means data loss.** Store at least one separate secure key backup. A USB device can fail.
- **FAT32 supports files only up to approximately 4 GB.** Larger key files need a different filesystem, such as exFAT.
- **Original filenames can remain visible** in the encrypted file's external name. Rename the encrypted file if the name itself is sensitive.
- **Some folder entries are skipped.** Symlinks, junctions, and special files are not archived; optional development-folder exclusion also omits corresponding contents. Exclusions are reported in the UI.
- Original files are not automatically securely erased. File metadata, permissions, and timestamps may not be preserved on restoration.
- Do not remove the USB drive until the application reports that writing has fully completed.

## Development

Run tests from the project source directory:

```bash
python3 -m unittest discover -s tests -v
```

The project is written in Python and Tkinter. Version **0.1.12** adds a persistent Japanese/English interface without changing the cryptographic format. Version 0.1.11 added Linux Mint desktop integration.

## Project links

- [ONE-TIME VAULT website](https://masato-lab.pages.dev/tools/one-time-vault)
- [MASATO LAB](https://masato-lab.pages.dev/)

---

*ONE-TIME VAULT — offline by design. Experimental cryptography; use with appropriate care.*
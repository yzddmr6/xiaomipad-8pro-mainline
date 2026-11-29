# Upgrade

## System updates

Open Software Updater, or run `sudo apt update && sudo apt full-upgrade`. Restart after a kernel update.

## First-time setup

Only on an older release that has never used the APT archive (1.5.0 or earlier), run these commands once on the tablet, then restart; a system already on the archive just runs `sudo apt update && sudo apt full-upgrade`.

```sh
wget -O piano-archive-keyring_1.2_all.deb https://github.com/yzddmr6/xiaomipad-8pro-mainline/releases/download/apt/piano-archive-keyring_1.2_all.deb
sudo apt install ./piano-archive-keyring_1.2_all.deb
sudo apt update && sudo apt full-upgrade
```

## Recovery

If the system fails to boot, reinstall using the [installation guide](INSTALL.en.md).

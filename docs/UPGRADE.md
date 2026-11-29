# 升级

## 日常更新

打开 Ubuntu「软件更新器」，或运行 `sudo apt update && sudo apt full-upgrade`。内核更新后重启。

## 首次接入

只在还没接入过 APT 源的旧版（1.5.0 及更早）上运行下面三行，然后重启；已经接入的系统直接运行 `sudo apt update && sudo apt full-upgrade`。

```sh
wget -O piano-archive-keyring_1.2_all.deb https://github.com/yzddmr6/xiaomipad-8pro-mainline/releases/download/apt/piano-archive-keyring_1.2_all.deb
sudo apt install ./piano-archive-keyring_1.2_all.deb
sudo apt update && sudo apt full-upgrade
```

## 恢复系统

如果系统无法启动，按 [安装指南](INSTALL.md)重装。

# Release history and current support

Current release: **v1.6.7**. See the [README](../README.en.md#hardware-support) or
[中文 README](../README.md#硬件支持) for the hardware support tables and usage instructions.

## Current support

Ubuntu 26.04 GNOME runs natively with Android dual boot. Supported features include
GPU-accelerated desktop and snap applications, 3200×2136 display with 60/90/120/144 Hz
selection, Night Light, touch input, magnetic keyboard, Wi-Fi, Bluetooth pairing and
audio, speaker playback, microphone recording, front and rear cameras, sensors,
auto-rotation, 5 Gbit/s USB host / OTG with docks, USB storage, keyboards and mice,
USB-C external displays (DisplayPort Alt Mode, tested at 4K 60 Hz as an extended
desktop) and the touch screen and USB ports built into such a monitor, charging and
system suspend. The power button locks the screen by default and
GNOME offers Power Saver, Balanced and Performance modes. Optional command-line virtual
machines run Ubuntu and Windows 11 ARM guests; see the [VM guide](VIRTUALIZATION.md).
Waydroid can use Adreno 830 hardware rendering. The M80p stylus supports pressure, hover and both barrel buttons.

The system player (GStreamer), Firefox (H.264/HEVC/VP9) and Chrome (H.264/VP9) use
hardware decoding automatically; AV1 uses software decoding. H.264/H.265 hardware
encoding is verified at 1080p and 4K. Multi-finger touch and volume keys work. The original adapter supports PPS fast
charging, with current adjusted to charge level and temperature; Preserve Battery Health continues to stop charging at 80% and resume at 75%. Keep the default
speaker volume cap because speaker protection is absent. System time is set from the network after boot.
Sensor calibration defaults are included; see the
[calibration instructions](../device/sensors/README.zh-CN.md) to use your own tablet's calibration.

Not yet supported: fingerprint, disk hibernation and hardware clock writes.

## Test configuration

Results are from one Xiaomi Pad 8 Pro (`piano`), model 25091RP04C (China), with
Snapdragon SM8750P, 16 GB RAM, 512 GB UFS and an unlocked bootloader. The stock build
is OS3.0.303.0.WPYCNXM on slot A. The current kernel is Linux 7.4-rc2 with the piano patches,
Ubuntu 26.04 Desktop ARM64 and Mesa 26.2 for desktop and snap applications; sensors
use the default calibration. The kernel input is pinned in
[kernel/source.json](../kernel/source.json). The v0.2.0 fresh installation was
verified on this unit; later versions were tested on the installed system. These
results do not establish support for other models, capacities or accessories.

## Completed work by release

### v1.6.7

开机校准后 Wi-Fi 芯片按原厂方式真正断电再上电，部分机器开机后扫得到网络却连不上的问题修复，固件崩溃后的恢复走同一条路径；国际版机器改用原厂国际版的 Wi-Fi 板级文件。装了 fcitx5 系输入法后登录即由 fcitx5 接管，候选框跟随光标、可触摸点选；IBus 快速切换输入法时不再崩溃；新增默认关闭的平板布局屏幕键盘扩展。外接显示器链路训练失败后不再整机重启，扩展坞跨睡眠后 USB 3 不再停在 USB 2 速度；“暂停电池充电”开关只反映用户设置；GPU 休眠时打开 GL 或 Vulkan 程序不再整屏卡约 1 秒；内核配置向 Ubuntu 默认内核看齐（BTF、跟踪、MGLRU、fscrypt 硬件加密等）。

After the boot-time calibration the Wi-Fi chip is really powered off and on again, as stock does, which fixes Wi-Fi that found networks but could not connect after boot on some units; recovery after a firmware crash takes the same path, and international units use the stock international Wi-Fi board file. With an fcitx5-based input method installed, fcitx5 takes over from login, with a candidate window that follows the cursor and accepts touch; IBus no longer crashes when input methods are switched quickly; a tablet-layout on-screen keyboard extension is available, off by default. A failed link training with an external display no longer restarts the tablet, USB 3 no longer stays at USB 2 speed on a dock after sleep, the "pause battery charging" toggle reflects only the user's setting, opening a GL or Vulkan program while the GPU sleeps no longer freezes the screen for about a second, and the kernel configuration follows Ubuntu's default kernel more closely (BTF, tracing, MGLRU, fscrypt with hardware encryption and more).

### v1.6.6

被系统强杀或退出时被信号打断的 GPU 程序，不再留下要到重启才释放的图形缓冲区和共享内存。开发者模式的 USB 连接按平板实际取用的电流声明功耗；新装系统预装 GunyahVM 1.8.0。

GPU applications that the system kills, or whose exit is interrupted by a signal, no longer leave graphics buffers and shared memory that stay allocated until a restart. The developer mode USB connection declares the current the tablet actually draws, and new installations include GunyahVM 1.8.0.

### v1.6.5

蓝牙改用本机的板级射频参数，扫描能收到周围设备的广播。Wi-Fi 固件更新为 HyperOS 4.0.6.0 中同一分支的新构建，有用户报告旧固件下每次开机出现的 SMMU 故障随之消失；WCN7860 补齐同系列芯片的设备参数，挂起时正在扫描的情况下唤醒后扫描不再卡住。触摸被取消后应用仍按这次触摸移动或调整窗口时，GNOME Shell 不再崩溃。系统按原厂方式应答键盘保护套的认证请求。安装步骤清空 `userdata` 时一并清除 `frp`，双系统的 Android 能设锁屏和指纹。`piano-check` 和启动镜像更新工具识别带 rc 的内核版本号；新装系统预装 GunyahVM 1.7.0。

Bluetooth uses this board's own RF parameters, so scans receive advertisements from nearby devices. The Wi-Fi firmware is a newer build of the same branch from HyperOS 4.0.6.0; a user reports that the SMMU faults logged on every boot with the old firmware are gone. The WCN7860 gets the device parameters of its sibling chips, and a scan that was running at suspend no longer hangs after resume. GNOME Shell no longer crashes when an application asks to move or resize a window with a touch the system has cancelled. The system answers the keyboard cover's authentication requests as the stock system does. The installation steps erase `frp` together with `userdata`, so Android in a dual boot can set a screen lock and fingerprint. `piano-check` and the boot image update tool recognize kernel versions with -rc; new installations include GunyahVM 1.7.0.

### v1.6.4

1.6.3 中 USB-C 外接显示器没有画面、拔插后平板可能重启的问题修好了，拔下显示器或扩展坞后 USB-C 口回到 USB 3；外接触摸屏的触摸落在外接显示器上，登录界面也一样。按电源键锁屏后马上合盖，系统不再停在挂起准备阶段长达 5 分钟，开盖恰逢进入挂起时会中止这次挂起。GunyahVM 虚拟机运行时合盖只锁屏熄屏，虚拟机继续运行；新装系统预装 GunyahVM 1.6.0。

The 1.6.3 regression in which a USB-C external display showed no picture and re-plugging it could restart the tablet is fixed, the USB-C port returns to USB 3 after a display or dock is unplugged, and touches on an external touch screen land on the external display, on the login screen as well. Locking with the power button and then closing the lid no longer leaves the system in suspend preparation for up to five minutes, and opening the lid just as the system enters suspend aborts the suspend. While a GunyahVM virtual machine runs, closing the lid locks the screen and turns it off and the virtual machine keeps running; new installations include GunyahVM 1.6.0.

### v1.6.3

1.1.1 到 1.6.2 的 USB 主机模式修好了：接鼠标、键盘、U 盘和扩展坞上的 USB 设备重新有反应，原因是 USB-C 驱动认错了接口节点；1.6.2 的扩展坞唤醒修复也从这一版起才真正起作用。显示器或扩展坞把四条 USB 3 高速通道都用来传画面时，它上面的触摸屏和 USB 口也能用，这时是 USB 2.0 速度，这项修复上游已经收下。KernelSU 切换模块 v0.2.2 写明作者和项目地址；新装系统预装 GunyahVM 1.5.1。

USB host mode from 1.1.1 through 1.6.2 is fixed: mice, keyboards, USB sticks and the USB devices on docks respond again; the USB-C driver had taken the wrong device-tree node for the port, and the 1.6.2 dock resume fix only takes effect from this release. When a monitor or dock uses all four SuperSpeed (USB 3) lanes for the picture, its touch screen and USB ports now work too, at USB 2.0 speed; the fix has been accepted upstream. The KernelSU switch module v0.2.2 names the author and the project URL, and new installations include GunyahVM 1.5.1.

### v1.6.2

电源模式重做：平衡模式下忙碌的处理器核心最低保持约 1.7 GHz，网页滑动和动画更跟手；性能模式优先响应；省电模式下带处理器下限的任务不再挤到两个大核上；音频、合成器这类实时线程不再被默认拉到最高频率。GunyahVM 给虚拟机线程设的处理器下限从这一版起生效，新装系统预装 GunyahVM 1.5.0。自动亮度改用 HyperOS 在这台平板上实际使用的曲线，并照原厂驱动的换算写进背光芯片；开着自动亮度时，手动调过的亮度在注销和重启后保留。挂起唤醒后，扩展坞上的 USB 设备会重新识别。内核方面，挂起时驱动卡住会在一分多钟后自动重启，读取存储更省处理器。

Power modes reworked: in Balanced, busy CPU cores stay at about 1.7 GHz or above, so web scrolling and animations keep up; Performance puts responsiveness first; in Power Saver, tasks with a CPU floor are no longer crowded onto the two prime cores; real-time threads such as audio and the compositor are no longer pushed to the highest frequency by default. The CPU floor GunyahVM sets for virtual-machine threads takes effect from this release, and fresh installations include GunyahVM 1.5.0. Automatic brightness follows the curve HyperOS actually uses on this tablet, converted to backlight chip values the way the stock driver does, and with automatic brightness on, the brightness you set is kept across logout and restart. After resume, USB devices on a dock are detected again. In the kernel, a driver that hangs during suspend now restarts the tablet after a little over a minute, and storage reads cost less CPU.

### v1.6.1

内存紧张、GPU 又在忙时，GPU 完成的通知不再等后台清理，回收内存时桌面和应用的线程也不再等 GPU，桌面和虚拟机不再卡住。GunyahVM 升到 1.4.0：虚拟机默认用足 CPU、内存和 GPU，显示跟随面板刷新率，开虚拟机前不用再先加载驱动。

When memory runs low while the GPU is busy, GPU completion no longer waits for background cleanup, and memory reclaim no longer makes desktop and application threads wait for the GPU, so the desktop and virtual machines no longer stall. GunyahVM 1.4.0 uses the CPU, memory and GPU in full by default, follows the panel refresh rate, and no longer needs drivers loaded by hand before a VM starts.

### v1.6.0

项目更新通过签名 APT 源分发，新安装的系统预装签名密钥。GunyahVM 可独立更新。

Fresh installations include the archive keyring for project updates through APT. GunyahVM can update independently.

内核的系统级缓存（LLCC）切片表改用社区提交到上游的 SM8750 修正，32 个切片全部与原厂配置一致。

The kernel system-level cache (LLCC) slice table now uses the SM8750 fix submitted upstream; all 32 slices match the stock configuration.

### v1.5.0

可从通知整组升级系统，从充电菜单暂停充电，并根据屏幕方向切换立体声声道。按本机环境光曲线调节亮度，登录界面保留重启前的亮度，USB 光驱可读取 ISO 9660、Joliet 与 UDF。

Update the whole system from the release notification, pause charging from the charging menu, and keep stereo aligned with the screen. Automatic brightness follows the tablet’s ambient-light curve. The login screen preserves brightness across reboots. USB optical drives read ISO 9660, Joliet and UDF.

### v1.4.1

整组升级或回退完成后，自动清掉旧的发布批次、旧内核、旧启动镜像备份和不再使用的旧包，只保留当前版本和用于回退的上一版。GunyahVM 升到 1.3.0，可以在平板上直接从 Apple 的服务器创建 macOS 虚拟机。任一颗电量计报告电芯内短路或超出安全工作区时，按原厂把充电电流降到八成；充电口检测到液体时保持 5 V、不进电荷泵，干了以后自动恢复快充。

After a full upgrade or a rollback, old release batches, old kernels, old boot image backups and packages that are no longer used are removed automatically; only the current version and the previous one kept for rollback remain. GunyahVM 1.3.0 creates macOS VMs on the tablet directly from Apple's servers. When either fuel gauge reports an internal short or a safe-operating-area alert, charging current drops to 80 %, as the stock firmware does; while liquid is detected in the charging port, charging stays at 5 V without the charge pump, and fast charging resumes once the port is dry.

### v1.4.0

连接有线电源时，GNOME 顶栏显示电池侧净充电功率和当前充电通路。 While wired power is connected, the GNOME top bar shows net battery charging power and the active charging protocol.

Wi-Fi 冷启动时先校准 WCN7860，再应用 22 dBm 的板级发射功率上限。实际功率受固件和监管域约束。

Wi-Fi calibrates the WCN7860 at cold boot before applying the 22 dBm board transmit-power limit. Actual power is subject to firmware and regulatory limits.

Waydroid 图形包支持 Adreno 830 硬件渲染，可从 GNOME 启动 Android 应用。 接着有线充电器时，锁屏或合盖后屏幕关闭，系统保持唤醒，快充可持续至充满。充满后仍保持唤醒，拔线后恢复正常休眠。 接电脑 SDP/CDP 口时可正常空闲挂起；开发者模式会保持连接。系统在本地记录输入和电池充电遥测。

Waydroid runs Android apps from GNOME with Adreno 830 hardware rendering. With a wired charger connected, locking the tablet or closing the cover turns off the screen. The system stays awake so fast charging can continue until full. It stays awake while the charger remains connected and resumes normal sleep behavior after unplugging. The tablet can suspend when idle on an SDP or CDP computer port; USB developer mode keeps the connection awake. Charging samples are recorded locally.

支持小米 MiPPS、第三方 PPS、QC3 class B 和 QC3.5 电荷泵快充，以及固定 PD 9 V 充电。系统根据电源能力、电芯温度和电压调节电流，接近充满时逐步降流，由 buck 完成恒压收尾。可恢复的供电或温度异常解除后会重新尝试快充。 原装充电器实测从 45% 充至满电约 38 分钟。

Supports Xiaomi MiPPS, third-party PPS, QC3 class B and QC3.5 charge-pump fast charging, and fixed 9 V USB PD. Charging current follows the supply capability, cell temperature and voltage. Current tapers near full charge and the buck converter finishes the constant-voltage phase. Fast charging resumes after recoverable supply or temperature conditions clear. With the original charger, charging from 45% to full took about 38 minutes in a measured run.

### v1.3.1

电荷泵按电芯温区调节充电，修复电池达到 40°C 即提前降流的问题。 修复大提交入队前的内存分配失败，修正 UDMABUF 写回内存的 GPU 映射属性。更新接电挂起策略，修复桌面注销和音频会话退出崩溃。

The charge pump follows the battery cell temperature profile, fixing premature current reduction at 40°C. Fix allocation failures before large GPU submissions reach the queue and correct GPU mappings for write-back UDMABUF memory. Update suspend policy on external power and fix desktop and audio session shutdown crashes.

### v1.3.0
Linux 7.4-rc2、NPU 离线演示、GNOME 硬件录屏、Mesa 驱动修复与系统切换保护；支持自动亮度。GunyahVM 1.2.0 支持 Linux 和 Windows 来宾。

Linux 7.4-rc2, an offline NPU demo, hardware screen recording in GNOME, Mesa driver fixes and system-switch safeguards. Automatic brightness is supported. GunyahVM 1.2.0 supports Linux and Windows guests.

### v1.2.1

- Host Mesa uses standard Ubuntu library paths, allowing sandboxed web processes to use Adreno 830 acceleration.
- Vulkan lists the Adreno 830 once instead of twice.
- Settings is updated to 50.3, retaining the power-button lock option.
- Complete release batches support upgrading and rolling back userspace packages together with the boot set.
- GunyahVM 1.1.0 keeps accelerated Linux guests working with the updated graphics packages.

### v1.2.0

A guarded overlay correction restores web pages and shared storage in Waydroid images that declare an absent OMX service.

The default packages remove the legacy USB debug console; normal maintenance uses developer-mode SSH.

Preinstalled GunyahVM graphical virtual-machine management.

### v1.1.1

- PPS fast charging with the original adapter adjusts current to charge level and temperature, while keeping Preserve Battery Health.
- Suspending right after turning the screen on no longer wakes the tablet immediately through the keyboard.
- Ambient-light readings no longer stop after the sensor is switched off and on.
- Rear torch control, with a check tool that verifies readback and restores the previous setting.
- Mesa 26.2.6, with upstream synchronization, rendering and concurrency fixes.
- A desktop notification appears when a new release is available; it can be turned off in settings.
- Migrating from the Firefox snap keeps existing user data.
- [Documentation and an offline preparation tool](RESTORE-STOCK.en.md) for restoring HyperOS from a dual-boot installation; the tool checks the tablet’s own GPT backups and does not flash the device.

### v1.1.0

- Preserve Battery Health in Settings → Power stops charging at 80% and resumes at 75%; while plugged in below the limit the tablet stays awake so charging stops on time.
- Closing the keyboard cover on external power locks the screen without suspending.
- If Ubuntu is unresponsive, holding both volume keys for 10 seconds with the cover open switches back to Android.
- `piano-check` reports system and hardware status; `piano-check --markdown` gives an issue-ready summary.
- Waydroid runs Android apps with software rendering; see the [Waydroid guide](WAYDROID.en.md).
- USB recovers after a USB-C display is unplugged, without a restart.
- Linux 7.2.15, with the Ubuntu generic kernel's USB and Bluetooth peripheral drivers.

### v1.0.0

- Windows 11 ARM virtual machines can be created from your own official ISO and used through a local VNC viewer; the firmware, test-signed drivers and media tools are an optional install.
- Regular users can create and manage ARM64 Ubuntu guests with SSH, NAT networking, persistent disks and restart after a clean shutdown.
- The VM tools are installed separately and the virtualization modules load only when needed; device and network actions each ask for administrator authorization.
- The [VM guide](VIRTUALIZATION.md) covers installation, creation, use and removal.
- The desktop and applications load the Adreno 830 Mesa build through the system library path instead of environment variables; Settings → System → About → System Details shows the correct GPU, and graphical programs started with sudo are hardware accelerated too.

### v0.10.0

- Camera auto exposure no longer flickers around bright areas and returns to normal brightness within about 1–3 seconds after the lens is covered or pointed at a light; the rear camera gain has finer steps.
- Both cameras report their real frame size and frame rate to applications, and incomplete frames are no longer passed on.
- Hardware video decoding finishes the old picture sequence correctly when the resolution changes; H.264/H.265 hardware encoding produces key frames on request.
- Error handling and resource cleanup are corrected when the USB-C display link fails to start.
- Charging reaches 100% at normal temperatures, with a lower termination voltage from 48 °C.
- The app center and other apps using Flutter's new renderer display text again.
- Wireless statistics no longer time out repeatedly after the router changes its channel or bandwidth.

### v0.9.2

- Fixes right-half horizontal lines, tearing and display corruption on affected BOE panels; confirmed by affected users after upgrading.
- Fixes a duplicate resource release during display driver initialization and improves cleanup when power or clock operations fail.
- Touchscreen Y orientation can be configured per device without changing the defaults on other tablets.
- Settings → System → About includes the author and a link to the project homepage.

### v0.9.1

- Both display links keep their clock running while the screen is on, instead of stopping and restarting it about 174 times per frame during blanking; the right-half corruption seen on some tablets after a fresh install is related to the second link.

### v0.9.0

- The second display link, which drives the right half of the screen, is brought up as the stock software does; the right-half corruption seen on some tablets after a fresh install is related to this link.
- The kernel is updated to Linux 7.2.14 with 619 upstream stable fixes.
- The Xiaomi keyboard with a touchpad has its touchpad detected automatically; keyboards without a touchpad are unaffected.

### v0.8.0

- In system sleep the whole chip now reaches a deep power-saving state, with the CX logic supply off and memory in self-refresh.
- The hardware clock keeps the correct time across reboots and switches to Android after the first network time sync.
- Image processing compute hotspots on the GPU are about 27–29% faster.
- The display defaults to 120 Hz, and on battery the tablet sleeps after five idle minutes.

### v0.7.1

- GPU compute performance improves by about 24% in Geekbench 6 Vulkan, with some workloads nearly doubling; the kernel is unchanged from v0.7.0.

### v0.7.0

- 11 more on-board temperature readings are available, and the task manager has a Temperature page listing every sensor with history graphs.
- Internal storage uses UFS multi-circular queues, one request queue and interrupt per CPU core.

### v0.6.2

- The task manager shows CPU temperature, the GPU model, frequency, temperature and utilisation, per-process GPU usage and each battery's temperature.
- Sound, sensors and USB-C come up on every boot; an occasional boot without them is fixed.

### v0.6.1

- The occasional single-frame whole-screen flash while touching the screen is fixed; touch response is steadier.
- The panel type (CSOT or BOE) is detected automatically and loads its own touch firmware, touch orientation and display initialization.
- The sensor service keeps the sensor registry updates written by the DSP.
- A sensor registry that keeps crashing the ADSP (no sound, no sensor data) is moved aside at boot and the default state is restored.
- The installation guide covers the partition layout of the 256 GB model.

### v0.6.0

- USB host and device modes run at 5 Gbit/s SuperSpeed in both Type-C orientations.
- USB-C external displays (DisplayPort Alt Mode) work in both orientations and with hot-plug; tested at 4K 60 Hz as an extended desktop.
- The system player (GStreamer), Firefox (H.264/HEVC/VP9) and Chrome (H.264/VP9) use hardware video decoding automatically.
- The maximum speaker volume has been increased.
- The default filesystem character set is UTF-8, including Chinese filenames on USB storage.

### v0.5.1

- Touch recovers reliably after the touch service restarts.
- Repeated quick logout and login cycles no longer stall the system.

### v0.5.0

- USB host / OTG for docks, USB storage, keyboards and mice, including charging while using a powered dock.
- The power button locks the screen by default and wakes the lock screen when pressed again.
- Power Saver, Balanced and Performance modes in GNOME, with Balanced as the default.
- Showtime and GStreamer playback dependencies installed by default, with software decoding fallback.
- The touch service retries with increasing delays instead of giving up when its stream cannot start.

### v0.4.0

- Touch works after switching to 120 or 60 Hz and reliably returns after screen on.
- Screen wake is about 0.3 seconds faster.
- Includes the camera and video display improvements from v0.3.2.

### v0.3.2

- Removed diagonal stripes in camera previews and video frames in GTK applications.
- Reduced CPU use during camera preview while retaining the optional BGRx output.

### v0.3.1

- Removed the brief garbled frame when turning the screen off, locking or suspending.
- Both cameras become available automatically in camera applications, with a working Snapshot preview.
- Touch recovers automatically after a touch service stream error.
- The power-button action is configurable in Settings → Power, with suspend as the default.

### v0.3.0

- Added GNOME Night Light and front/rear camera capture with fixed rear focus.
- Enabled system suspend with timer, power-button, keyboard and cover-open wake.
- Added keyboard wake with the screen off and from suspend.
- Added H.264/H.265/VP9 hardware decoding and H.264/H.265 encoding at 1080p and 4K.
- Improved refresh-rate switching, screen off/on, charging restoration after suspend,
  microphone recording level and desktop/snap graphics compatibility.
- Supported upgrades from v0.2.0 without repartitioning or reflashing the root image.

### v0.2.0

- Delivered the first fully verified fresh installation and Android/Ubuntu switching
  from Ubuntu, Android's KernelSU module and host Fastboot.
- Added native 3200×2136 display at 144 Hz, adjustable brightness, screen off/on and
  touch recovery after screen on.
- Enabled Adreno 830 acceleration for the desktop and snap applications, including Firefox,
  and verified 1080p H.264 hardware decoding.
- Delivered Wi-Fi, microphone recording, speaker playback with capped volume,
  magnetic keyboard input, sensors and auto-rotation with the keyboard detached.
- Added battery and temperature reporting, installation assistance and upgrade documentation.

## Usage notes

- Some HEVC videos may drop a small number of frames in Firefox.
- After an OTG device is unplugged, a plain OTG adapter plugged in next may not be detected; plug a charger or computer cable in and out once, or use a dock.

Installation and maintenance instructions are in [INSTALL.en.md](INSTALL.en.md),
[UPGRADE.en.md](UPGRADE.en.md) and [FLASHING.en.md](FLASHING.en.md).

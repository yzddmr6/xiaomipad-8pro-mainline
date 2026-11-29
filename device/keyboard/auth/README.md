# Keyboard cover authentication

The keyboard cover asks the tablet to authenticate it before it enables all of its functions. The kernel
driver (`hid-nanosic-wn8030`) passes the keyboard's challenge to `/dev/nanosic_auth`; this daemon has the
stock `devauth` trusted application compute the token in the TEE and writes the token back to the driver.
A request the keyboard made before the daemon opened the device is answered when it opens.

`piano-device-support` builds it as `/usr/libexec/piano-keyboard-auth`, installs the TA as
`/usr/lib/piano-keyboard-auth/devauth.mbn` and starts it with `piano-keyboard-auth.service` once
`/dev/nanosic_auth` and `/dev/tee0` exist.

## Sources

| Path | Origin |
|---|---|
| `main.c` | `main.c` of [sheng_devauth](https://github.com/ianchb/sheng_devauth) at `bac03b5`, by map220v and ianchb (the Xiaomi Pad 6S Pro service). Changed: the TA directory, and a token is written back only when `devauth` returns one (status 0, or `0xaa00000d`: the token is computed and only storing the UID list fails, which needs the file system listener and RPMB writes that are not provided); a failed read or write of the driver ends the daemon with a failure status, so systemd restarts it. |
| `minkipc/` | [qualcomm/minkipc](https://github.com/qualcomm/minkipc) at `ff9eaf9`, the RPMB listener (`listeners/librpmbservice`), `listeners/listenercbo` and the `libminkadaptor` headers. Changed: the RPMB listener is read only (UFS: counter and data reads only; eMMC: not opened). |
| `generated/` | Headers generated from the `listenercbo` IDL of the same minkipc commit with [mink-idl-compiler](https://github.com/quic/mink-idl-compiler) (idlc 0.2.0). |
| `include/` | `IQSEEComCompat.h` and `IQSEEComCompatAppLoader.h` from `idl/` of sheng_devauth `bac03b5`. |
| `lib/` | `libminkadaptor.a`, `libqcomtee.a` and `libqcbor.a` from `libs/` of sheng_devauth `bac03b5`, built from minkipc, [quic-teec](https://github.com/quic/quic-teec) and [QCBOR](https://github.com/laurencelundblade/QCBOR); their licences are in `lib/LICENSE`. |
| `devauth.mbn` | The stock `devauth` TA: `image/devauth.mdt` and `devauth.b00`–`.b08` of the `modem_a` partition of OS3.0.303.0.WPYCNXM joined into one image, contents unmodified. |

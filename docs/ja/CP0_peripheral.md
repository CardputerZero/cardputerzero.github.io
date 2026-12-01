# 4. CardputerZero ペリフェラル開発・デバッグガイド

本ガイドでは、CardputerZero のペリフェラルのハードウェアおよびソフトウェアインターフェースについて説明します。各セクションは [V0.6 回路図](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702.pdf) の機能ブロックに沿って構成されています。信号名はハードウェアデバッグの共通言語です。GPIO と I2C アドレスは、必ずデバイスツリーおよび実際の基板リビジョンと照合してください。

出典：[CardputerZero Template Wiki](https://github.com/CardputerZero/Template/wiki/Peripheral-Development-Guide)。

> **注意：** 本ガイドのシェルコマンドは、自身のデバイスでの開発・デバッグを目的としています。公開するアプリを root 権限で実行することはできません。

- 電源ネットワーク

![電源ネットワーク](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_02.png)

- システムブロック図

![システムブロック図](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_01.png)

## 電源

本セクションでは電源経路と電源スイッチについて説明します。回路図の 02〜05 ページには、USB-C／EXT 入力、IP2315 充電 IC、BQ27220、電源経路切替、SY7088／SY8003 降圧コンバータ、各電源レールの過電圧保護（OVP）が示されています。システムの電源投入シーケンスは `VSYS_5V` -> `CM0_5V` -> `CM0_3V3` -> `VSYS_3V3` -> `VSYS_5V` です。

- USB 入力、充電、バッテリー、電源経路

![USB 入力、充電、バッテリー、電源経路](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_03.png)

- 電源スイッチと電圧調整経路

![電源スイッチと電圧調整経路](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_04.png)

システムの電源関連ノードを確認します：

```shell
# レギュレータ名、状態、出力電圧を表示
$ grep -H . /sys/class/regulator/*/{name,state,microvolts} 2>/dev/null
/sys/class/regulator/regulator.0/name:regulator-dummy
/sys/class/regulator/regulator.1/name:backlight-vcc
/sys/class/regulator/regulator.2/name:cam-dummy-reg
/sys/class/regulator/regulator.3/name:3v3
/sys/class/regulator/regulator.4/name:5v0
/sys/class/regulator/regulator.5/name:cam1-reg
/sys/class/regulator/regulator.5/state:disabled
/sys/class/regulator/regulator.1/microvolts:3300000
/sys/class/regulator/regulator.3/microvolts:3300000
/sys/class/regulator/regulator.4/microvolts:5000000
```

BQ27220 バッテリー残量計（Fuel Gauge）はカーネルの電源ドライバによって管理されます。関連する sysfs エントリは以下のとおりです：

- バッテリーおよび電源デバイスを一覧表示

```shell
$ ls /sys/class/power_supply
bq27220-0
```

- バッテリーの状態を表示

```shell
$ cat /sys/class/power_supply/bq27220-0/status
Charging
```

- バッテリー残量（%）を表示

```shell
$ cat /sys/class/power_supply/bq27220-0/capacity
83
```

- バッテリー電圧（単位：μV）を表示

```shell
$ cat /sys/class/power_supply/bq27220-0/voltage_now
3868000
```

- バッテリー電流（単位：μA）を表示

```shell
$ cat /sys/class/power_supply/bq27220-0/current_now
289000
```

- バッテリー温度を表示（通常は 0.1 °C 単位）

```shell
$ cat /sys/class/power_supply/bq27220-0/temp
309
```

アプリで表示する値は、これらのファイルを参照してください。

## CM0 I/O ピン

回路図の 6 ページには CM0 のピン多重化が示されています。

- ピン多重化

![ピン多重化](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_05.png)

デバイスの debugfs で GPIO を確認します：

```shell
$ cat /sys/kernel/debug/gpio
gpiochip0: 54 GPIOs, parent: platform/3f200000.gpio, pinctrl-bcm2835:
 gpio-0   (ID_SDA              )
 gpio-1   (ID_SCL              )
 gpio-2   (GPIO2               )
 gpio-3   (GPIO3               )
 gpio-4   (GPIO4               |grove_fun           ) out lo
 gpio-5   (GPIO5               )
 gpio-6   (GPIO6               |irq                 ) in  hi IRQ
 gpio-7   (GPIO7               |spi0 CS1            ) out hi ACTIVE LOW
 gpio-8   (GPIO8               |spi0 CS0            ) out hi ACTIVE LOW
 gpio-9   (GPIO9               )
 gpio-10  (GPIO10              )
 gpio-11  (GPIO11              )
 gpio-12  (GPIO12              |gpio-ir-transmitter@) out lo
 gpio-13  (GPIO13              |ir-receiver@d       ) in  hi IRQ ACTIVE LOW
 gpio-14  (GPIO14              )
 gpio-15  (GPIO15              )
 gpio-16  (GPIO16              )
 gpio-17  (GPIO17              |Headphone detection ) in  lo IRQ
 gpio-18  (GPIO18              )
 gpio-19  (GPIO19              )
 gpio-20  (GPIO20              )
 gpio-21  (GPIO21              )
 gpio-22  (GPIO22              )
 gpio-23  (GPIO23              )
 gpio-24  (GPIO24              |enable              ) out hi
 gpio-25  (GPIO25              |dc                  ) out hi
 gpio-26  (GPIO26              )
 gpio-27  (GPIO27              |interrupt           ) in  hi IRQ
 gpio-28  (HDMI_HPD_N          |hpd                 ) in  hi ACTIVE LOW
 gpio-29  (STATUS_LED_N        |ACT                 ) out hi ACTIVE LOW
 gpio-30  (BT_CTS              )
 gpio-31  (BT_RTS              )
 gpio-32  (BT_TXD              )
 gpio-33  (BT_RXD              )
 gpio-34  (WIFI_SD_CLK         )
 gpio-35  (WIFI_SD_CMD         )
 gpio-36  (WIFI_SD_D0          )
 gpio-37  (WIFI_SD_D1          )
 gpio-38  (WIFI_SD_D2          )
 gpio-39  (WIFI_SD_D3          )
 gpio-40  (CAM_GPIO            |cam1_regulator      ) out lo
 gpio-41  (WL_ON               )
 gpio-42  (BT_ON               |shutdown            ) out hi
 gpio-43  (EMMC_REENABLE_N     )
 gpio-44  (SDA0                )
 gpio-45  (SCL0                )
 gpio-46  (INT_SDA             )
 gpio-47  (INT_SCL             )
 gpio-48  (SD_CLK              )
 gpio-49  (SD_CMD              )
 gpio-50  (SD_D0               )
 gpio-51  (SD_D1               )
 gpio-52  (SD_D2               )
 gpio-53  (SD_D3               )
 ...
```

デバイスツリーからは sysfs を介して CM0 と基板の情報も取得できます：

- 基板モデルを表示

```shell
$ cat /sys/firmware/devicetree/base/model
Raspberry Pi Compute Module 0 Rev 1.0
```

- 互換デバイス名を表示

```shell
$ cat /sys/firmware/devicetree/base/compatible
raspberrypi,0-compute-modulebrcm,bcm2837
```

- Linux カーネルバージョンを表示

```shell
$ uname -r
6.18.34-v8
```

GPIO 名とピン多重化の設定はデバイスツリーに由来します。ペリフェラルを追加または変更する前に、[m5stack-linux-dtoverlays](https://github.com/m5stack/m5stack-linux-dtoverlays) で対応するデバイスツリーオーバーレイを確認してください。

### Wi-Fi と Bluetooth

Wi-Fi と Bluetooth は CM0 モジュールに内蔵されています。回路図の CM0 部分には `WiFi_ON`、`BT_ON` および無線インターフェースが示されています。Linux の起動後、Wi-Fi はネットワークインターフェース、Bluetooth は HCI（Host Controller Interface）デバイスとして認識されます。アプリでは通常 NetworkManager と BlueZ で管理します。

- 無線デバイスがブロックされているか確認

```shell
$ rfkill list
0: hci0: Bluetooth
	Soft blocked: no
	Hard blocked: no
1: phy0: Wireless LAN
	Soft blocked: no
	Hard blocked: no
```

- すべてのネットワークインターフェースを一覧表示

```shell
$ ip link
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
3: wlan0: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 qdisc fq_codel state DOWN mode DORMANT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
```

- Wi-Fi デバイスの状態を表示

```shell
$ nmcli device status
DEVICE         TYPE      STATE                   CONNECTION
eth0           ethernet  connected               Wired connection 1
lo             loopback  connected (externally)  lo
wlan0          wifi      disconnected            --
p2p-dev-wlan0  wifi-p2p  disconnected            --
```

- 周辺の Wi-Fi ネットワークを一覧表示

```shell
$ nmcli device wifi list
IN-USE  BSSID              SSID                          MODE   CHAN  RATE        SIGNAL  BARS  SECURITY
        **:**:**:**:**:**  DeepSpace9                    Infra  9     270 Mbit/s  100     ▂▄▆█  WPA2
        **:**:**:**:**:**  M5****Lab                     Infra  11    270 Mbit/s  100     ▂▄▆█  WPA2
        **:**:**:**:**:**  o****n                        Infra  11    405 Mbit/s  94      ▂▄▆█  WPA1 WPA2
        **:**:**:**:**:**  i**t                          Infra  1     270 Mbit/s  85      ▂▄▆█  WPA2
        **:**:**:**:**:**  D***JIXZ                      Infra  11    130 Mbit/s  80      ▂▄▆_  WPA1 WPA2
        **:**:**:**:**:**  M5Stack                       Infra  6     130 Mbit/s  45      ▂▄__  WPA1 WPA2
        **:**:**:**:**:**  M5Stack-Guest                 Infra  6     130 Mbit/s  35      ▂▄__  WPA1 WPA2
        **:**:**:**:**:**  M5Stack                       Infra  6     130 Mbit/s  30      ▂___  WPA1 WPA2
```

- Bluetooth コントローラを一覧表示

```shell
$ bluetoothctl list
Controller **:**:**:**:**:** cardputerzero [default]
```

- Bluetooth コントローラの詳細情報を表示

```shell
$ bluetoothctl show
Controller **:**:**:**:**:** (public)
	Manufacturer: 0x0131 (305)
	Version: 0x0b (11)
	Name: cardputerzero
	Alias: cardputerzero
	Class: 0x00400000 (4194304)
	Powered: yes
	PowerState: on
	Discoverable: no
	DiscoverableTimeout: 0x000000b4 (180)
	Pairable: no
	UUID: Generic Attribute Profile (00001801-0000-1000-8000-00805f9b34fb)
	UUID: Generic Access Profile    (00001800-0000-1000-8000-00805f9b34fb)
	UUID: SIM Access                (0000112d-0000-1000-8000-00805f9b34fb)
	UUID: PnP Information           (00001200-0000-1000-8000-00805f9b34fb)
	UUID: A/V Remote Control Target (0000110c-0000-1000-8000-00805f9b34fb)
	UUID: A/V Remote Control        (0000110e-0000-1000-8000-00805f9b34fb)
	UUID: Device Information        (0000180a-0000-1000-8000-00805f9b34fb)
	Modalias: usb:v1D6Bp0246d0552
	Discovering: no
	Roles: central
	Roles: peripheral
Advertising Features:
	ActiveInstances: 0x00 (0)
	SupportedInstances: 0x05 (5)
	SupportedIncludes: tx-power
	SupportedIncludes: appearance
	SupportedIncludes: local-name
	SupportedCapabilities.MinTxPower: 0xfffffff0 (-16)
	SupportedCapabilities.MaxTxPower: 0x000c (12)
	SupportedCapabilities.MaxAdvLen: 0x1f (31)
	SupportedCapabilities.MaxScnRspLen: 0x1f (31)
```

> **注意：** ネットワークデバイスや接続の管理には [libnm-dev](https://packages.debian.org/trixie/libnm-dev) を使用してください。開発の詳細は[使用ガイド](https://networkmanager.dev/docs/libnm/latest/usage.html)を参照してください。[bluez](https://packages.debian.org/trixie/bluez) は Linux 公式の Bluetooth プロトコルスタックです。開発の詳細は [BlueZ ドキュメント](https://bluez.readthedocs.io/en/latest/) を参照してください。

## M5IOE1 ピン

回路図の 7 ページ左上には、M5IOE1 I/O エキスパンダのピン配置が示されています。M5IOE1 は I2C1 のアドレス `0x4F` で CM0 と通信します。EXT USB/GPIO 切替、Grove 5 V、EXT 5 V 出力の有効化、キーボード LED などの基板機能を制御します。

> **注意：** M5IOE1 は M5Stack が開発した多機能 I/O エキスパンダです。CardputerZero 専用ファームウェアを書き込んだ Puya PY32L020 マイクロコントローラを使用し、I2C アドレスは `0x4F` です。

- M5IOE1、USB、Ethernet、SD

![M5IOE1 とペリフェラル](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_06.png)

- システムの I2C バスを一覧表示

```shell
$ i2cdetect -l
i2c-0	i2c       	i2c-11-mux (chan_id 0)          	I2C adapter
i2c-1	i2c       	bcm2835 (i2c@7e804000)          	I2C adapter
i2c-2	i2c       	bcm2835 (i2c@7e805000)          	I2C adapter
i2c-10	i2c       	i2c-11-mux (chan_id 1)          	I2C adapter
i2c-11	i2c       	bcm2835 (i2c@7e205000)          	I2C adapter
```

> **注意：** HAT の I2C コネクタと Grove の I2C コネクタは、どちらも `i2c-1` を使用します。

- I2C1 バスをスキャン

```shell
$ i2cdetect -y 1
     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
00:                         -- -- -- -- -- -- -- --
10: UU -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
20: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
30: -- -- UU -- UU -- -- -- -- -- -- -- -- -- -- --
40: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- UU
50: -- -- -- -- -- UU -- -- -- -- -- -- -- -- -- --
60: -- -- -- -- -- -- -- -- UU -- -- -- -- -- -- --
70: -- -- -- -- -- -- -- --
```

> **警告：** アドレスに `UU` が表示される場合、そのデバイスはカーネルドライバによって使用されています。ユーザー空間から直接アクセスせず、ドライバの sysfs インターフェースを使用してください。16 進数のアドレスが表示される場合、デバイスは未使用で、ユーザー空間からアクセスできます。

- gpiod でピン情報を確認

```shell
$ gpioinfo -c 2
gpiochip2 - 14 lines:
	line   0:	unnamed         	output consumer=ext_usb_gpio_fun
	line   1:	unnamed         	input
	line   2:	unnamed         	input
	line   3:	unnamed         	output consumer=grove_5v_out
	line   4:	unnamed         	input
	line   5:	unnamed         	input
	line   6:	unnamed         	input
	line   7:	unnamed         	output active-low consumer=capslock-led
	line   8:	unnamed         	output active-low consumer=fn-led
	line   9:	unnamed         	output
	line  10:	unnamed         	output active-low consumer=tables-sel-led
	line  11:	unnamed         	output active-low consumer=disabled
	line  12:	unnamed         	output consumer=ext_5v_out
	line  13:	unnamed         	output
```

- またはデバイスの debugfs で確認

```shell
$ cat /sys/kernel/debug/gpio
...
gpiochip2: 14 GPIOs, parent: i2c/1-004f, m5ioe1, can sleep:
 gpio-0   (                    |ext_usb_gpio_fun    ) out lo
 gpio-3   (                    |grove_5v_out        ) out lo
 gpio-7   (                    |capslock-led        ) out hi ACTIVE LOW
 gpio-8   (                    |fn-led              ) out hi ACTIVE LOW
 gpio-10  (                    |tables-sel-led      ) out hi ACTIVE LOW
 gpio-11  (                    |disabled            ) out hi ACTIVE LOW
 gpio-12  (                    |ext_5v_out          ) out lo
```

Linux では、以下の `/sys/class/leds/` ノードから M5IOE1 の機能を簡単に制御できます：

- M5IOE1 が公開する制御ノードを一覧表示

```shell
$ ls /sys/class/leds/ext_usb_gpio_fun /sys/class/leds/grove_5v_out /sys/class/leds/ext_5v_out /sys/class/leds/grove_fun
/sys/class/leds/ext_5v_out:
brightness  device  max_brightness  power  subsystem  trigger  uevent

/sys/class/leds/ext_usb_gpio_fun:
brightness  device  max_brightness  power  subsystem  trigger  uevent

/sys/class/leds/grove_5v_out:
brightness  device  max_brightness  power  subsystem  trigger  uevent

/sys/class/leds/grove_fun:
brightness  device  max_brightness  power  subsystem  trigger  uevent
```

- 現在の EXT 5 V の状態を表示

```shell
$ cat /sys/class/leds/ext_5v_out/brightness
0
```

0 はオフ、1（255）はオンを示します。

- 現在の Grove 5 V の状態を表示

```shell
cat /sys/class/leds/grove_5v_out/brightness
0
```

0 はオフ、1（255）はオンを示します。

- HAT の USB/GPIO 機能切替状態を表示

```shell
$ cat /sys/class/leds/ext_usb_gpio_fun/brightness
0
```

0 は GPIO26 と GPIO23 が汎用 GPIO として動作することを示し、1（255）は USB D+ と D- に切り替えることを示します。

- Grove インターフェースの機能切替状態を表示

```shell
$ cat /sys/class/leds/grove_fun/brightness
0
```

0 は Grove ポートの UART モード、1（255）はピンを I2C モードに切り替えることを示します。

> **ヒント：** これらのファイルを読み書きすることで、電源や切替機能を制御できます。詳細は後述の HAT.PORT セクションを参照してください。

## USB 100 Mbps Ethernet

オンボード Ethernet は USB-100 Mbps Ethernet 変換チップを使用します。回路図の 7 ページでは、USB 側がハブ、ネットワーク側が RJ45 ジャックに接続されています。Linux はこれを標準 Ethernet インターフェースとして登録します。

- USB Ethernet チップが列挙されているか確認

```shell
$ lsusb
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 002: ID 05e3:0610 Genesys Logic, Inc. Hub
Bus 001 Device 003: ID 0fe6:9900 ICS Advent USB 10/100 LAN
```

- Ethernet インターフェース名と現在の状態を表示

```shell
$ ip link
...
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
...
```

- NetworkManager で有線接続の状態を表示

```shell
$ nmcli device status
DEVICE         TYPE      STATE                   CONNECTION
eth0           ethernet  connected               Wired connection 1
```

- インターフェースの IP アドレスを表示

```shell
$ ip address show eth0
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
    inet 192.168.10.105/24 brd 192.168.10.255 scope global dynamic noprefixroute eth0
       valid_lft 38602sec preferred_lft 38602sec
    inet6 ****::****:****:****:****/64 scope link noprefixroute
       valid_lft forever preferred_lft forever
```

- ケーブルのリンク状態とネゴシエーション速度を確認

```shell
$ ethtool eth0
Settings for eth0:
	Supported ports: [  ]
	Supported link modes:   Not reported
	Supported pause frame use: No
	Supports auto-negotiation: No
	Supported FEC modes: Not reported
	Advertised link modes:  Not reported
	Advertised auto-negotiation: No
	Advertised FEC modes: Not reported
	Speed: 100Mb/s
	Duplex: Unknown! (255)
	Auto-negotiation: off
	Port: Twisted Pair
	PHYAD: 0
	Transceiver: internal
	MDI-X: Unknown
netlink error: Operation not permitted
        Current message level: 0x00000007 (7)
                               drv probe link
	Link detected: yes
```

- ゲートウェイへの到達性をテスト

```shell
$ ping -c 4 192.168.10.1
PING 192.168.10.1 (192.168.10.1) 56(84) bytes of data.
64 bytes from 192.168.10.1: icmp_seq=1 ttl=64 time=0.947 ms
64 bytes from 192.168.10.1: icmp_seq=2 ttl=64 time=0.668 ms
64 bytes from 192.168.10.1: icmp_seq=3 ttl=64 time=0.902 ms
64 bytes from 192.168.10.1: icmp_seq=4 ttl=64 time=0.936 ms

--- 192.168.10.1 ping statistics ---
4 packets transmitted, 4 received, 0% packet loss, time 3009ms
rtt min/avg/max/mdev = 0.668/0.863/0.947/0.113 ms
```

> **注意：** ゲートウェイアドレスは、利用しているネットワークの実際のアドレスに置き換えてください。

## USB 2.0 ハブ

オンボードハブは CM0 の USB 2.0 ポート 1 つを USB-A、左側の USB-C、オンボード Ethernet、HAT に拡張します。これらのペリフェラルが列挙されるには、ハブが正常に動作している必要があります。

```shell
# USB バスとハブポートをツリー表示
lsusb -t
```

## USB HOST/DEVICE モード切替

回路図の 7 ページ中央の `USB_SW` 信号は、CM0 の USB ホスト／デバイス経路の切替に使用されます。

> **注意：** この切替は CM0 自体の USB ロールを変更するもので、EXT.HAT-USB が使用する `ext_usb_gpio_fun` 信号とは別です。USB_SW はソフトウェアで制御できません。左側の USB Type-C と USB Type-A コネクタの間にある DIP スイッチで物理的に切り替えます。

- ホストモードで USB バスを表示

```shell
$ lsusb -t
/:  Bus 001.Port 001: Dev 001, Class=root_hub, Driver=dwc2/1p, 480M
    |__ Port 001: Dev 002, If 0, Class=Hub, Driver=hub/4p, 480M
        |__ Port 001: Dev 003, If 0, Class=Communications, Driver=cdc_ether, 480M
        |__ Port 001: Dev 003, If 1, Class=CDC Data, Driver=cdc_ether, 480M
```

- USB デバイスコントローラを一覧表示し、デバイスモードでの UDC の状態を確認

```shell
$ ls /sys/class/udc
3f980000.usb
$ cat /sys/class/udc/3f980000.usb/state
not attached
```

- USB デバイスの挿入・取り外し・再列挙を監視

```shell
sudo udevadm monitor --kernel --subsystem-match=usb
monitor will print the received events for:
KERNEL - the kernel uevent

KERNEL[5286.792102] add      /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3 (usb)
KERNEL[5286.796438] add      /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3/1-1.3:1.0 (usb)
KERNEL[5286.798684] bind     /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3/1-1.3:1.0 (usb)
KERNEL[5286.799411] bind     /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3 (usb)
KERNEL[5291.492659] unbind   /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3/1-1.3:1.0 (usb)
KERNEL[5291.492826] remove   /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3/1-1.3:1.0 (usb)
KERNEL[5291.496268] unbind   /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3 (usb)
KERNEL[5291.496451] remove   /devices/platform/soc/3f980000.usb/usb1/1-1/1-1.3 (usb)
```

ホストモードでは、システムが外部 USB デバイスを列挙します。デバイスモードでは、別のホストが CM0 を USB Gadget として認識できます。USB ロールは通常、デバイスツリーとシステムサービスで設定されます。

## SD カード

MicroSD カードは CM0 の SDIO ピンに直接接続されています。Linux はこれを `/dev/mmcblk*` ブロックデバイスとして登録し、ファイルシステムをディレクトリにマウントします。

- SD カードのブロックデバイス、ファイルシステム、マウントポイントを表示

```shell
$ lsblk
NAME        MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0         7:0    0  415M  0 loop
mmcblk0     179:0    0 29.1G  0 disk
├─mmcblk0p1 179:1    0  128M  0 part /boot/firmware
└─mmcblk0p2 179:2    0   29G  0 part /
zram0       254:0    0  415M  0 disk [SWAP]
```

- MMC デバイスノードを一覧表示

```shell
$ ls /dev/mmcblk*
/dev/mmcblk0  /dev/mmcblk0p1  /dev/mmcblk0p2
```

- 現在のマウント情報を表示

```shell
$ findmnt
TARGET                                        SOURCE         FSTYPE      OPTIONS
/                                             /dev/mmcblk0p2 ext4        rw,noatime
├─/sys                                        sysfs          sysfs       rw,nosuid,nodev,noexec,relatime
│ ├─/sys/kernel/security                      securityfs     securityfs  rw,nosuid,nodev,noexec,relatime
│ ├─/sys/fs/cgroup                            cgroup2        cgroup2     rw,nosuid,nodev,noexec,relatime,nsdelegate,memory_recursiveprot
│ ├─/sys/fs/pstore                            none           pstore      rw,nosuid,nodev,noexec,relatime
│ ├─/sys/fs/bpf                               bpf            bpf         rw,nosuid,nodev,noexec,relatime,mode=700
│ ├─/sys/kernel/debug                         debugfs        debugfs     rw,nosuid,nodev,noexec,relatime
│ ├─/sys/kernel/tracing                       tracefs        tracefs     rw,nosuid,nodev,noexec,relatime
│ ├─/sys/fs/fuse/connections                  fusectl        fusectl     rw,nosuid,nodev,noexec,relatime
│ └─/sys/kernel/config                        configfs       configfs    rw,nosuid,nodev,noexec,relatime
├─/proc                                       proc           proc        rw,relatime
│ └─/proc/sys/fs/binfmt_misc                  systemd-1      autofs      rw,relatime,fd=37,pgrp=1,timeout=0,minproto=5,maxproto=5,direct,pipe_ino=38
│   └─/proc/sys/fs/binfmt_misc                binfmt_misc    binfmt_misc rw,nosuid,nodev,noexec,relatime
├─/dev                                        udev           devtmpfs    rw,nosuid,relatime,size=173656k,nr_inodes=43414,mode=755
│ ├─/dev/pts                                  devpts         devpts      rw,nosuid,noexec,relatime,gid=5,mode=620,ptmxmode=000
│ ├─/dev/shm                                  tmpfs          tmpfs       rw,nosuid,nodev,inode64
│ └─/dev/mqueue                               mqueue         mqueue      rw,nosuid,nodev,noexec,relatime
├─/run                                        tmpfs          tmpfs       rw,nosuid,nodev,noexec,relatime,size=85196k,mode=755
│ ├─/run/lock                                 tmpfs          tmpfs       rw,nosuid,nodev,noexec,relatime,size=1024k
│ ├─/run/credentials/systemd-journald.service tmpfs          tmpfs       ro,nosuid,nodev,noexec,relatime,nosymfollow,size=1024k,nr_inodes=1024,mode=700
│ ├─/run/user/103                             tmpfs          tmpfs       rw,nosuid,nodev,relatime,size=42596k,nr_inodes=10649,mode=700,uid=103,gid=1
│ └─/run/user/1000                            tmpfs          tmpfs       rw,nosuid,nodev,relatime,size=42596k,nr_inodes=10649,mode=700,uid=1000,gid=
├─/boot/firmware                              /dev/mmcblk0p1 vfat        rw,relatime,fmask=0022,dmask=0022,codepage=437,iocharset=ascii,shortname=mi
└─/tmp                                        tmpfs          tmpfs       rw,nosuid,nodev,nr_inodes=1048576
```

- ディスクの空き容量を表示

```shell
$ df -h
Filesystem      Size  Used Avail Use% Mounted on
udev            170M     0  170M   0% /dev
tmpfs            84M  2.7M   81M   4% /run
/dev/mmcblk0p2   29G  1.9G   26G   7% /
tmpfs           208M  108K  208M   1% /dev/shm
tmpfs           5.0M     0  5.0M   0% /run/lock
tmpfs           1.0M     0  1.0M   0% /run/credentials/systemd-journald.service
/dev/mmcblk0p1  128M   24M  105M  19% /boot/firmware
tmpfs           208M     0  208M   0% /tmp
tmpfs            42M   16K   42M   1% /run/user/1000
tmpfs            42M   20K   42M   1% /run/user/103
```

## RTC（リアルタイムクロック）

RTC は回路図の 8 ページ左上にあり、I2C1 のアドレス `0x32` に接続されています。電源オフ時にも時刻を保持します。Linux では通常 `/dev/rtc0` として登録され、`/sys/class/rtc/` で状態を確認できます。

- RTC、IMU、LCD、IR、HAT

![RTC、IMU、LCD、IR、HAT](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_07.png)

- RTC デバイスノードを一覧表示

```shell
$ ls /dev/rtc /dev/rtc0
/dev/rtc  /dev/rtc0
```

```shell
$ sudo hwclock --show
2026-09-08 11:25:23.260675+08:00
```

- RTC 名を表示

```shell
$ cat /sys/class/rtc/rtc0/name
rtc-ds1307 1-0032
```

> **注意：** 実際の RTC チップは [RX8130CE](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1132/RX8130CE_cn-Register-Datasheet.pdf) です。

## IMU（慣性計測ユニット）

BMI270 6 軸 IMU は回路図の 8 ページ右上にあり、I2C アドレスは `0x68` です。一部の構成には BMM150 磁気センサも搭載されています。カーネルドライバをロードすると、Linux IIO（Industrial I/O）を通じてセンサの生データとスケール値を取得できます。

- IIO デバイスを一覧表示

```shell
$ ls /sys/bus/iio/devices
iio:device0  iio:device1  iio:device
```

- IIO デバイス名を表示

```shell
$ cat /sys/bus/iio/devices/iio:device0/name
bmi27
$ cat /sys/bus/iio/devices/iio:device1/name
m5ioe1
$ cat /sys/bus/iio/devices/iio:device2/name
bmm150
```

> **注意：** 実際のデバイス名に基づいてディレクトリとファイルを選択してください。`iio:deviceN` の番号は検出順序によって変わることがあります。

- X 軸加速度の生データを読み取る

```shell
cat /sys/bus/iio/devices/iio:device0/in_accel_x_raw
-351
```

- 加速度のスケール値を読み取る

```shell
cat /sys/bus/iio/devices/iio:device0/in_accel_scale
0.002394
```

- X 軸角速度の生データを読み取る

```shell
$ cat /sys/bus/iio/devices/iio:device0/in_anglvel_x_raw
131
```

- ジャイロセンサのスケール値を読み取る

```shell
$ cat /sys/bus/iio/devices/iio:device0/in_anglvel_scale
0.001065
```

> **ヒント：** 他の軸も同様の方法で読み取れます。`raw × scale` で物理量を計算し、データをキャリブレーションしてください。実装例は [Compass アプリ](https://github.com/CardputerZero/Compass) を参照してください。

## LCD ディスプレイ

LCD は SPI0 で画像データを転送します。`G25_LCD_DC` はコマンドまたはデータの選択、`G5_LCD_TE` はフレーム同期、`PYG10_BL_PWM` はバックライトの制御に使用されます。

- フレームバッファデバイスを一覧表示

```shell
ls /dev/fb*
/dev/fb0  /dev/fb_lcd
```

- フレームバッファのパラメータを表示

```shell
$ fbset -i

mode "320x170"
    geometry 320 170 320 170 16
    timings 0 0 0 0 0 0 0
    rgba 5/11,6/5,5/0,0/0
endmode

Frame buffer device information:
    Name        : panel-mipi-dbid
    Address     : 0
    Size        : 110592
    Type        : PACKED PIXELS
    Visual      : TRUECOLOR
    XPanStep    : 1
    YPanStep    : 1
    YWrapStep   : 0
    LineLength  : 640
    Accelerator : No
```

> **注意：** `fbset` ユーティリティは `sudo apt install fbset` で別途インストールしてください。

- DRM デバイスを一覧表示

```shell
$ ls /dev/dri
by-path  card0  card1  cardputer-zero-internal  renderD128
```

- 現在のバックライト輝度を表示

```shell
$ cat /sys/class/backlight/backlight/brightness
75
```

- バックライトの最大輝度を表示

```shell
$ cat /sys/class/backlight/backlight/max_brightness
100
```

- バックライト輝度を 50% に設定

```shell
$ echo 50 | sudo tee /sys/class/backlight/backlight/brightness
50
```

> **ヒント：** 現在の Linux では、グラフィックス操作のバックエンドとして [DRM（Direct Rendering Manager）](https://www.kernel.org/doc/html/v6.18/gpu/drm-mm.html) の使用が推奨されています。

## IR（赤外線）送受信

赤外線受信には `G13_IR_RX`、送信には `G12_IR_TX` を使用します。デバイスツリーのロード後、Linux の rc-core は `/sys/class/rc/` にデバイスを作成し、`/dev/lirc*` キャラクタデバイスを提供します。

- 赤外線リモコンデバイスを一覧表示

```shell
$ ls /sys/class/rc
rc0  rc1  rc2
```

- LIRC デバイスノードを一覧表示

```shell
$ ls /dev/lirc*
/dev/lirc0  /dev/lirc1
```

- 赤外線ドライバ名とデバイス名を表示

```shell
$ cat /sys/class/rc/rc0/uevent
DRV_NAME=gpio-ir-tx
DEV_NAME=GPIO IR Bit Banging Transmitter
$ cat /sys/class/rc/rc1/uevent
NAME=rc-rc6-mce
DRV_NAME=gpio_ir_recv
DEV_NAME=gpio_ir_recv
```

> **ヒント：** [liblirc-dev](https://packages.debian.org/trixie/liblirc-dev) は赤外線デバイス用のユーザー空間ライブラリです。[liblirc ドキュメント](https://www.lirc.org/api-docs/html/index.html) を参照してください。

## HAT.PORT

HAT.PORT は制御可能な 5 V および 3.3 V 電源と、I2C1、SPI0、UART、GPIO、USB を提供します。レベルシフタを介して CM0 の 3.3 V 信号を外部コネクタに接続します。拡張モジュールの使用前に、電圧、インターフェースモード、消費電力を確認してください。

- 現在の HAT 5 V の状態を表示

```shell
cat /sys/class/leds/ext_5v_out/brightness
```

- SPI デバイスを一覧表示

```shell
$ ls /dev/spidev*
/dev/spidev0.1
```

> **注意：** 上部の HAT コネクタでは GPIO7 を CS1（チップセレクト）として使用します。CS0 はデフォルトで LCD に割り当てられます。

- UART デバイスを一覧表示

```shell
$ ls /dev/ttyS*
/dev/ttyS0
```

- I2C1 デバイスを確認

```shell
$ i2cdetect -y 1
```

- GPIO22、GPIO23、GPIO26 の現在の使用状況を表示

```shell
$ gpioinfo -c 0
gpiochip0 - 54 lines:
    ...
	line  22:	"GPIO22"        	input
	line  23:	"GPIO23"        	input
	line  26:	"GPIO26"        	input
    ...
```

以下のコマンドは拡張モジュールへの電源供給を制御します。実行前にモジュールを接続し、短絡がないことを確認してください：

- HAT 5 V 出力を有効化

```shell
echo 1 | sudo tee /sys/class/leds/ext_5v_out/brightness
```

- HAT 5 V 出力を無効化

```shell
echo 0 | sudo tee /sys/class/leds/ext_5v_out/brightness
```

## EXT.HAT-USB

EXT.HAT-USB はアナログスイッチで USB と GPIO を切り替えます。GPIO モードでは GPIO22、GPIO23、GPIO26 を使用でき、USB モードでは関連するピンをオンボード USB ハブに接続します。

- USB/GPIO モードの制御値を表示

```shell
cat /sys/class/leds/ext_usb_gpio_fun/brightness
```

- GPIO23/26 を USB モードに切替

```shell
echo 1 | sudo tee /sys/class/leds/ext_usb_gpio_fun/brightness
```

- GPIO23/26 を GPIO モードに復帰

```shell
echo 0 | sudo tee /sys/class/leds/ext_usb_gpio_fun/brightness
```

## キーボード

回路図の 9 ページにはマトリクスキーボードコントローラ TCA8418 が示されており、I2C アドレスは `0x34` です。`G27_KB_INT` はキー割り込みを CM0 に通知します。カーネルドライバがマトリクスを標準の Linux 入力イベントに変換するため、アプリで直接スキャンする必要はありません。

- マトリクスキーボードとインジケータ LED

![キーボードとインジケータ LED](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_08.png)

- すべての入力デバイスを一覧表示

```shell
$ cat /proc/bus/input/devices
...
I: Bus=0018 Vendor=0001 Product=0001 Version=0001
N: Name="tca8418c"
P: Phys=
S: Sysfs=/devices/platform/soc/3f804000.i2c/i2c-1/1-0034/input/input3
U: Uniq=
H: Handlers=sysrq kbd leds event3
B: PROP=0
B: EV=20013
B: KEY=300000000 3800000400 effc87fefffff fbbfffffffffcffe
B: MSC=10
B: LED=2
```

- 各入力イベントのデバイス名を表示

```shell
$ grep -H . /sys/class/input/event*/device/name
...
/sys/class/input/event3/device/name:tca8418c
```

- イベントデバイスノードを一覧表示

```shell
$ ls /dev/input/event*
/dev/input/event0  /dev/input/event1  /dev/input/event2  /dev/input/event3
```

- キーイベントを監視

```shell
sudo evtest /dev/input/event3
```

> **注意：** `/dev/input/eventX` の番号は変わることがあります。デバイス名と対応するキー機能に基づいてノードを選択してください。`sudo apt install evtest` で `evtest` をインストールします。他のアプリがキーボードを排他的に使用している場合は、テスト前に解放してください。

Caps Lock、Fn などのキーボード LED は M5IOE1 によって制御され、`/sys/class/leds/` 以下にノードが作成されます。

## オーディオコーデック

回路図の 10 ページには ES8390 オーディオコーデックが示されており、I2C アドレスは `0x10` です。音声データは I2S で転送され、`G24_SPK_EN` がスピーカーアンプを制御します。3.5 mm ジャックはヘッドホン検出とマイクチャンネルの切替にも対応します。

- オーディオコーデック、スピーカー、ヘッドホン、マイク

![オーディオコーデック](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_09.png)

- ALSA サウンドカードを一覧表示

```shell
$ cat /proc/asound/cards
 0 [ES8389Audio    ]: cardputerzero-a - ES8389-Audio
                      ES8389-Audio
```

- 再生デバイスを一覧表示

```shell
$ aplay -l
**** List of PLAYBACK Hardware Devices ****
card 0: ES8389Audio [ES8389-Audio], device 0: (null)-ES8389 HiFi ES8389 HiFi-0 [(null)-ES8389 HiFi ES8389 HiFi-0]
  Subdevices: 0/1
  Subdevice #0: subdevice #0
```

- 録音デバイスを一覧表示

```shell
$ arecord -l
**** List of CAPTURE Hardware Devices ****
card 0: ES8389Audio [ES8389-Audio], device 0: (null)-ES8389 HiFi ES8389 HiFi-0 [(null)-ES8389 HiFi ES8389 HiFi-0]
  Subdevices: 1/1
  Subdevice #0: subdevice #0
```

- 左右チャンネルのテスト音を再生

```shell
speaker-test -c 2 -t sine -l 1

speaker-test 1.2.14

Playback device is default
Stream parameters are 48000Hz, S16_LE, 2 channels
Sine wave rate is 440.0000Hz
...
```

- 3 秒間の音声を一時ファイルに録音

```shell
$ arecord -f S16_LE -r 48000 -c 2 -d 3 /tmp/audio-test.wav
Recording WAVE '/tmp/audio-test.wav' : Signed 16 bit Little Endian, Rate 48000 Hz, Stereo
```

- 録音ファイルを再生

```shell
$ aplay /tmp/audio-test.wav
```

ヘッドホンの挿入検出も Linux 入力イベントとして提供されます：

- ヘッドホン検出デバイスを特定し、挿抜イベントを監視

```shell
grep -n "ES8389-Audio Headphones" /proc/bus/input/devices

# ヘッドホンの挿抜イベントを監視。eventX を該当するノードに置き換える
sudo evtest /dev/input/eventX
```

> **注意：** Raspberry Pi では、アプリケーション層で PipeWire（PulseAudio/PJ 互換）を優先し、下層の ALSA は PipeWire に管理させることを推奨します。極めて低いレイテンシ、排他的なデバイスアクセス、ハードウェア制御が必要な場合のみ ALSA を直接使用してください。miniaudio はクロスプラットフォームの再生、録音、デコードに適しています。Linux では ALSA バックエンドを明示的に選択するか、アプリ内のエンジンとして使用し PipeWire/PulseAudio 経由で出力します。複数のオーディオスタックがデバイスを競合して使用しないようにしてください。サンプルレート、チャンネル数、バッファ設定を早期に統一し、`pw-top`、`pactl`、`alsamixer` で各層のレイテンシやデバイスの問題を調査してください。

## 外部インターフェースの概要

回路図の 11 ページでは外部コネクタがまとめられており、各コネクタの電源、保護部品、信号配線を確認しやすくなっています。

- USB-C、USB-A、RJ45、HDMI、カメラ、Grove、HAT BTB

![外部コネクタ](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_10.png)

### 左側 USB-C と USB-A

左側の USB-C と USB-A は、オンボードハブが提供するホストデータポートです。両者で 1 A の電流制限を共有します。USB-A の 5 V 電源レールは出力専用です。

### RJ45

RJ45 はオンボード USB Ethernet チップに接続され、リンク状態を示す LED を備えています。

### GROVE

Grove インターフェースは UART と I2C1 を切り替えられます。回路図によると、`GROVE_SW` が Low のとき UART、High のとき I2C を選択します。`G17_GROVE_EN` は Grove の 5 V 電源を制御し、最大出力電流は 0.5 A です。

```shell
# 現在の Grove モードを表示：0 は UART、1 は I2C
cat /sys/class/leds/grove_fun/brightness

# 現在の Grove 5 V の状態を表示
cat /sys/class/leds/grove_5v_out/brightness

# I2C モードで I2C1 をスキャン
i2cdetect -y 1

# UART モードでシリアルポートのパラメータを表示
stty -F /dev/ttyS0
```

以下のコマンドはインターフェースと電源を切り替えます。インターフェースが使用されていないときに、1 つずつ実行してください：

```shell
# UART モードに切替
echo 0 | sudo tee /sys/class/leds/grove_fun/brightness

# I2C モードに切替
echo 1 | sudo tee /sys/class/leds/grove_fun/brightness

# Grove 5 V を有効化
echo 1 | sudo tee /sys/class/leds/grove_5v_out/brightness

# Grove 5 V を無効化
echo 0 | sudo tee /sys/class/leds/grove_5v_out/brightness
```

### HDMI

HDMI インターフェースは TMDS 映像、DDC、CEC、HPD ホットプラグ検出、5 V 電源を提供します。Linux DRM は `/sys/class/drm/card*-HDMI-*/` ディレクトリを作成します。

```shell
# DRM デバイスを一覧表示
ls -l /dev/dri

# HDMI コネクタを一覧表示
ls -d /sys/class/drm/*HDMI*

# HDMI が接続されているか確認
cat /sys/class/drm/card0-HDMI-A-1/status

# HDMI が対応する解像度を表示
cat /sys/class/drm/card0-HDMI-A-1/modes

# HDMI が有効か確認
cat /sys/class/drm/card0-HDMI-A-1/enabled
```

DRM カード名やコネクタ名は異なる場合があります。先に `/sys/class/drm` を調べてから、`status`、`modes`、`enabled` を読み取ってください。実装例は `src/platform/hdmi_service.cpp`、HDMI オーバーレイは [m5stack-linux-dtoverlays](https://github.com/m5stack/m5stack-linux-dtoverlays) を参照してください。

### カメラ

カメラインターフェースは MIPI CSI で画像を転送し、I2C0 でセンサを設定します。`CAM_3V3` がカメラに電源を供給します。Linux は Media Controller と libcamera で CSI カメラを管理します。

```shell
# ビデオデバイスノードを一覧表示
ls -l /dev/video*

# Media Controller デバイスを一覧表示
ls -l /dev/media*

# カメラのメディアグラフを表示
media-ctl -p

# V4L2 カメラを一覧表示
v4l2-ctl --list-devices

# カメラが対応するフォーマットを一覧表示
v4l2-ctl --device /dev/video0 --list-formats-ext

# libcamera が検出した CSI カメラを一覧表示
libcamera-hello --list-cameras

# カメラの DMA ヒープを表示
ls -l /dev/dma_heap/default_cma_region
```

> **注意：** Raspberry Pi では、カメラの主なインターフェースとして [libcamera](https://docs.libcamera.org/master/) を使用してください。デバイス検出、センサ設定、ISP、フレーム処理を担当します。

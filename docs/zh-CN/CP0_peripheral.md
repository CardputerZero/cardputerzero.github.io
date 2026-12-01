# 4. CardputerZero 外设开发与调试指南

本指南介绍 CardputerZero 外设的硬件及软件接口，并按照 [V0.6 原理图](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702.pdf) 中的功能模块组织各章节。信号名称是硬件调试的通用语言，请务必根据设备树（Device Tree）和实际硬件版本核对 GPIO 与 I2C 地址。

来源：[CardputerZero Template Wiki](https://github.com/CardputerZero/Template/wiki/Peripheral-Development-Guide)。

> **注意：** 本指南中的 Shell 命令适用于在自己的设备上进行开发和调试。发布的应用不得以 root 权限运行。

- 电源网络

![电源网络](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_02.png)

- 系统框图

![系统框图](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_01.png)

## 电源

本节介绍电源路径及电源开关。原理图第 02–05 页展示了 USB-C 和 EXT 输入、IP2315 充电芯片、BQ27220、电源路径切换、SY7088/SY8003 降压转换器以及各电源轨的过压保护（OVP）。系统上电顺序为 `VSYS_5V` -> `CM0_5V` -> `CM0_3V3` -> `VSYS_3V3` -> `VSYS_5V`。

- USB 输入、充电、电池与电源路径

![USB 输入、充电、电池与电源路径](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_03.png)

- 电源开关及稳压路径

![电源开关及稳压路径](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_04.png)

查看系统中的电源相关节点：

```shell
# 显示稳压器名称、状态和输出电压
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

BQ27220 电池电量计（Fuel Gauge）由内核的电源驱动管理。相关 sysfs 节点如下：

- 列出电池和电源设备

```shell
$ ls /sys/class/power_supply
bq27220-0
```

- 查看电池状态

```shell
$ cat /sys/class/power_supply/bq27220-0/status
Charging
```

- 查看剩余电量（%）

```shell
$ cat /sys/class/power_supply/bq27220-0/capacity
83
```

- 查看电池电压（单位：μV）

```shell
$ cat /sys/class/power_supply/bq27220-0/voltage_now
3868000
```

- 查看电池电流（单位：μA）

```shell
$ cat /sys/class/power_supply/bq27220-0/current_now
289000
```

- 查看电池温度（通常以 0.1 °C 为单位）

```shell
$ cat /sys/class/power_supply/bq27220-0/temp
309
```

应用中显示的数值可参考这些文件。

## CM0 I/O 引脚

原理图第 6 页展示了 CM0 引脚复用。

- 引脚复用

![引脚复用](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_05.png)

通过设备的 debugfs 查看 GPIO：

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

设备树还通过 sysfs 导出 CM0 及板卡信息：

- 查看板卡型号

```shell
$ cat /sys/firmware/devicetree/base/model
Raspberry Pi Compute Module 0 Rev 1.0
```

- 查看兼容设备名称

```shell
$ cat /sys/firmware/devicetree/base/compatible
raspberrypi,0-compute-modulebrcm,bcm2837
```

- 查看 Linux 内核版本

```shell
$ uname -r
6.18.34-v8
```

GPIO 名称和引脚复用配置来自设备树。在新增或修改外设前，请确认 [m5stack-linux-dtoverlays](https://github.com/m5stack/m5stack-linux-dtoverlays) 中对应的设备树覆盖文件（Device Tree Overlay）。

### Wi-Fi 与蓝牙

Wi-Fi 和蓝牙集成在 CM0 模组中。原理图的 CM0 部分展示了 `WiFi_ON`、`BT_ON` 及无线接口。Linux 启动后，Wi-Fi 表现为网络接口，蓝牙表现为 HCI（Host Controller Interface，主机控制器接口）设备。应用通常通过 NetworkManager 和 BlueZ 管理二者。

- 检查无线设备是否被禁用

```shell
$ rfkill list
0: hci0: Bluetooth
	Soft blocked: no
	Hard blocked: no
1: phy0: Wireless LAN
	Soft blocked: no
	Hard blocked: no
```

- 列出所有网络接口

```shell
$ ip link
1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN mode DEFAULT group default qlen 1000
    link/loopback 00:00:00:00:00:00 brd 00:00:00:00:00:00
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
3: wlan0: <NO-CARRIER,BROADCAST,MULTICAST,UP> mtu 1500 qdisc fq_codel state DOWN mode DORMANT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
```

- 查看 Wi-Fi 设备状态

```shell
$ nmcli device status
DEVICE         TYPE      STATE                   CONNECTION
eth0           ethernet  connected               Wired connection 1
lo             loopback  connected (externally)  lo
wlan0          wifi      disconnected            --
p2p-dev-wlan0  wifi-p2p  disconnected            --
```

- 列出附近的 Wi-Fi 网络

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

- 列出蓝牙控制器

```shell
$ bluetoothctl list
Controller **:**:**:**:**:** cardputerzero [default]
```

- 查看蓝牙控制器的详细信息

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

> **注意：** 使用 [libnm-dev](https://packages.debian.org/trixie/libnm-dev) 管理网络设备和连接，开发详情参见[使用指南](https://networkmanager.dev/docs/libnm/latest/usage.html)。[bluez](https://packages.debian.org/trixie/bluez) 是 Linux 官方蓝牙协议栈，开发详情参见 [BlueZ 文档](https://bluez.readthedocs.io/en/latest/)。

## M5IOE1 引脚

原理图第 7 页左上方展示了 M5IOE1 I/O 扩展器的引脚定义。M5IOE1 通过 I2C1 与 CM0 通信，地址为 `0x4F`。它负责 EXT USB/GPIO 切换、Grove 5 V、EXT 5 V 输出使能和键盘指示灯等板载功能。

> **注意：** M5IOE1 是 M5Stack 开发的多功能 I/O 扩展器，采用烧录了 CardputerZero 专用固件的 Puya PY32L020 微控制器，I2C 地址为 `0x4F`。

- M5IOE1、USB、以太网和 SD

![M5IOE1 及外设](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_06.png)

- 列出系统中的 I2C 总线

```shell
$ i2cdetect -l
i2c-0	i2c       	i2c-11-mux (chan_id 0)          	I2C adapter
i2c-1	i2c       	bcm2835 (i2c@7e804000)          	I2C adapter
i2c-2	i2c       	bcm2835 (i2c@7e805000)          	I2C adapter
i2c-10	i2c       	i2c-11-mux (chan_id 1)          	I2C adapter
i2c-11	i2c       	bcm2835 (i2c@7e205000)          	I2C adapter
```

> **注意：** HAT 的 I2C 接口和 Grove 的 I2C 接口均使用 `i2c-1`。

- 扫描 I2C1 总线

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

> **警告：** 地址处显示 `UU` 表示该设备已被内核驱动占用。不要从用户空间直接访问，应使用驱动提供的 sysfs 接口。显示十六进制地址则表示设备尚未被占用，可从用户空间访问。

- 使用 gpiod 查看引脚信息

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

- 或通过设备的 debugfs 查看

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

Linux 提供以下 `/sys/class/leds/` 节点，可方便地控制 M5IOE1 功能：

- 列出 M5IOE1 导出的控制节点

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

- 查看当前 EXT 5 V 状态

```shell
$ cat /sys/class/leds/ext_5v_out/brightness
0
```

0 表示关闭；1（255）表示开启。

- 查看当前 Grove 5 V 状态

```shell
cat /sys/class/leds/grove_5v_out/brightness
0
```

0 表示关闭；1（255）表示开启。

- 查看 HAT USB/GPIO 功能选择

```shell
$ cat /sys/class/leds/ext_usb_gpio_fun/brightness
0
```

0 表示 GPIO26 和 GPIO23 为通用 GPIO；1（255）表示将其复用为 USB D+ 和 D-。

- 查看 Grove 接口功能选择

```shell
$ cat /sys/class/leds/grove_fun/brightness
0
```

0 表示 Grove 接口处于 UART 模式；1（255）表示将引脚切换至 I2C 模式。

> **提示：** 可通过读写这些文件控制电源和切换功能。详情参见下文 HAT.PORT 章节。

## USB 转 100 Mbps 以太网

板载以太网使用 USB 转 100 Mbps 以太网芯片。原理图第 7 页中，其 USB 端连接至集线器，网络端连接至 RJ45 接口。Linux 将其注册为标准以太网接口。

- 检查 USB 以太网芯片是否已枚举

```shell
$ lsusb
Bus 001 Device 001: ID 1d6b:0002 Linux Foundation 2.0 root hub
Bus 001 Device 002: ID 05e3:0610 Genesys Logic, Inc. Hub
Bus 001 Device 003: ID 0fe6:9900 ICS Advent USB 10/100 LAN
```

- 查看以太网接口名称及当前状态

```shell
$ ip link
...
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
...
```

- 查看 NetworkManager 中的有线连接状态

```shell
$ nmcli device status
DEVICE         TYPE      STATE                   CONNECTION
eth0           ethernet  connected               Wired connection 1
```

- 查看接口的 IP 地址

```shell
$ ip address show eth0
2: eth0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel state UP mode DEFAULT group default qlen 1000
    link/ether **:**:**:**:**:** brd ff:ff:ff:ff:ff:ff
    inet 192.168.10.105/24 brd 192.168.10.255 scope global dynamic noprefixroute eth0
       valid_lft 38602sec preferred_lft 38602sec
    inet6 ****::****:****:****:****/64 scope link noprefixroute
       valid_lft forever preferred_lft forever
```

- 检查网线连接状态和协商速率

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

- 测试网关是否可达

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

> **注意：** 请将网关地址替换为当前网络实际使用的地址。

## USB 2.0 集线器

板载集线器（Hub）将 CM0 的一路 USB 2.0 接口扩展至 USB-A、左侧 USB-C、板载以太网和 HAT。只有集线器正常工作，这些外设才能被枚举。

```shell
# 以树形结构显示 USB 总线和集线器端口
lsusb -t
```

## USB HOST/DEVICE 模式切换

原理图第 7 页中央的 `USB_SW` 信号用于切换 CM0 的 USB 主机（Host）/ 设备（Device）路径。

> **注意：** 该开关切换的是 CM0 自身的 USB 角色，与 EXT.HAT-USB 使用的 `ext_usb_gpio_fun` 信号不同。USB_SW 不受软件控制，而是通过左侧 USB Type-C 与 USB Type-A 接口之间的拨码开关进行硬件切换。

- 查看主机模式下的 USB 总线

```shell
$ lsusb -t
/:  Bus 001.Port 001: Dev 001, Class=root_hub, Driver=dwc2/1p, 480M
    |__ Port 001: Dev 002, If 0, Class=Hub, Driver=hub/4p, 480M
        |__ Port 001: Dev 003, If 0, Class=Communications, Driver=cdc_ether, 480M
        |__ Port 001: Dev 003, If 1, Class=CDC Data, Driver=cdc_ether, 480M
```

- 列出系统的 USB 设备控制器并查看设备模式下的 UDC 状态

```shell
$ ls /sys/class/udc
3f980000.usb
$ cat /sys/class/udc/3f980000.usb/state
not attached
```

- 监控 USB 设备插入、移除及重新枚举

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

在主机模式下，系统枚举外接 USB 设备；在设备模式下，另一台主机可将 CM0 识别为 USB Gadget。USB 角色通常由设备树和系统服务配置。

## SD 卡

MicroSD 卡直接连接 CM0 的 SDIO 引脚。Linux 将其注册为 `/dev/mmcblk*` 块设备，随后将文件系统挂载至目录。

- 查看 SD 卡块设备、文件系统和挂载点

```shell
$ lsblk
NAME        MAJ:MIN RM  SIZE RO TYPE MOUNTPOINTS
loop0         7:0    0  415M  0 loop
mmcblk0     179:0    0 29.1G  0 disk
├─mmcblk0p1 179:1    0  128M  0 part /boot/firmware
└─mmcblk0p2 179:2    0   29G  0 part /
zram0       254:0    0  415M  0 disk [SWAP]
```

- 列出 MMC 设备节点

```shell
$ ls /dev/mmcblk*
/dev/mmcblk0  /dev/mmcblk0p1  /dev/mmcblk0p2
```

- 查看当前挂载信息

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

- 查看磁盘剩余空间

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

## RTC 实时时钟

RTC 位于原理图第 8 页左上方，通过 I2C1 连接，地址为 `0x32`。RTC 可在设备断电时保持计时；Linux 通常将其注册为 `/dev/rtc0`，并在 `/sys/class/rtc/` 下提供状态信息。

- RTC、IMU、LCD、IR 和 HAT

![RTC、IMU、LCD、IR 和 HAT](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_07.png)

- 列出 RTC 设备节点

```shell
$ ls /dev/rtc /dev/rtc0
/dev/rtc  /dev/rtc0
```

```shell
$ sudo hwclock --show
2026-09-08 11:25:23.260675+08:00
```

- 查看 RTC 名称

```shell
$ cat /sys/class/rtc/rtc0/name
rtc-ds1307 1-0032
```

> **注意：** 实际 RTC 芯片为 [RX8130CE](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1132/RX8130CE_cn-Register-Datasheet.pdf)。

## IMU 惯性测量单元

BMI270 六轴 IMU 位于原理图第 8 页右上方，I2C 地址为 `0x68`。部分配置还包含 BMM150 磁力计。内核驱动加载后，Linux IIO（Industrial I/O）接口会提供传感器的原始值和缩放系数。

- 列出 IIO 设备

```shell
$ ls /sys/bus/iio/devices
iio:device0  iio:device1  iio:device
```

- 查看 IIO 设备名称

```shell
$ cat /sys/bus/iio/devices/iio:device0/name
bmi27
$ cat /sys/bus/iio/devices/iio:device1/name
m5ioe1
$ cat /sys/bus/iio/devices/iio:device2/name
bmm150
```

> **注意：** 请根据实际设备名称选择目录和文件。`iio:deviceN` 的编号可能随设备探测顺序而变化。

- 读取 X 轴加速度原始值

```shell
cat /sys/bus/iio/devices/iio:device0/in_accel_x_raw
-351
```

- 读取加速度缩放系数

```shell
cat /sys/bus/iio/devices/iio:device0/in_accel_scale
0.002394
```

- 读取 X 轴角速度原始值

```shell
$ cat /sys/bus/iio/devices/iio:device0/in_anglvel_x_raw
131
```

- 读取陀螺仪缩放系数

```shell
$ cat /sys/bus/iio/devices/iio:device0/in_anglvel_scale
0.001065
```

> **提示：** 其他轴可采用相同方法读取。通过 `raw × scale` 计算物理量，并对数据进行校准。参考实现参见 [Compass 应用](https://github.com/CardputerZero/Compass)。

## LCD 显示屏

LCD 通过 SPI0 传输图像。`G25_LCD_DC` 用于选择命令或数据，`G5_LCD_TE` 提供帧同步信号，`PYG10_BL_PWM` 控制背光。

- 列出帧缓冲设备

```shell
ls /dev/fb*
/dev/fb0  /dev/fb_lcd
```

- 查看帧缓冲参数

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

> **注意：** `fbset` 工具需使用 `sudo apt install fbset` 单独安装。

- 列出 DRM 设备

```shell
$ ls /dev/dri
by-path  card0  card1  cardputer-zero-internal  renderD128
```

- 查看当前背光亮度

```shell
$ cat /sys/class/backlight/backlight/brightness
75
```

- 查看最大背光亮度

```shell
$ cat /sys/class/backlight/backlight/max_brightness
100
```

- 将背光亮度设置为 50%

```shell
$ echo 50 | sudo tee /sys/class/backlight/backlight/brightness
50
```

> **提示：** 现代 Linux 系统推荐使用 [DRM（Direct Rendering Manager，直接渲染管理器）](https://www.kernel.org/doc/html/v6.18/gpu/drm-mm.html) 作为图形操作的后端。

## IR 红外发射与接收

红外接收使用 `G13_IR_RX`，红外发射使用 `G12_IR_TX`。设备树加载后，Linux rc-core 会在 `/sys/class/rc/` 下创建设备，并提供 `/dev/lirc*` 字符设备。

- 列出红外遥控设备

```shell
$ ls /sys/class/rc
rc0  rc1  rc2
```

- 列出 LIRC 设备节点

```shell
$ ls /dev/lirc*
/dev/lirc0  /dev/lirc1
```

- 查看红外驱动和设备名称

```shell
$ cat /sys/class/rc/rc0/uevent
DRV_NAME=gpio-ir-tx
DEV_NAME=GPIO IR Bit Banging Transmitter
$ cat /sys/class/rc/rc1/uevent
NAME=rc-rc6-mce
DRV_NAME=gpio_ir_recv
DEV_NAME=gpio_ir_recv
```

> **提示：** [liblirc-dev](https://packages.debian.org/trixie/liblirc-dev) 是用于红外设备的用户空间开发库，参见 [liblirc 文档](https://www.lirc.org/api-docs/html/index.html)。

## HAT.PORT

HAT.PORT 提供可控制的 5 V 和 3.3 V 电源，以及 I2C1、SPI0、UART、GPIO 和 USB 接口。电平转换器将 CM0 的 3.3 V 信号连接到外部接口。使用扩展模块前，务必确认电压、接口模式及功耗。

- 查看当前 HAT 5 V 状态

```shell
cat /sys/class/leds/ext_5v_out/brightness
```

- 列出 SPI 设备

```shell
$ ls /dev/spidev*
/dev/spidev0.1
```

> **注意：** 顶部 HAT 接口使用 GPIO7 作为 CS1 片选信号，CS0 默认分配给 LCD。

- 列出 UART 设备

```shell
$ ls /dev/ttyS*
/dev/ttyS0
```

- 检查 I2C1 设备

```shell
$ i2cdetect -y 1
```

- 查看 GPIO22、GPIO23 和 GPIO26 当前占用情况

```shell
$ gpioinfo -c 0
gpiochip0 - 54 lines:
    ...
	line  22:	"GPIO22"        	input
	line  23:	"GPIO23"        	input
	line  26:	"GPIO26"        	input
    ...
```

以下命令用于控制扩展模块供电，执行前请连接模块并检查有无短路：

- 开启 HAT 5 V 输出

```shell
echo 1 | sudo tee /sys/class/leds/ext_5v_out/brightness
```

- 关闭 HAT 5 V 输出

```shell
echo 0 | sudo tee /sys/class/leds/ext_5v_out/brightness
```

## EXT.HAT-USB

EXT.HAT-USB 使用模拟开关在 USB 和 GPIO 之间切换。GPIO 模式下提供 GPIO22、GPIO23、GPIO26；USB 模式下则将相关引脚连接至板载 USB 集线器。

- 查看 USB/GPIO 模式控制值

```shell
cat /sys/class/leds/ext_usb_gpio_fun/brightness
```

- 将 GPIO23/26 切换至 USB 模式

```shell
echo 1 | sudo tee /sys/class/leds/ext_usb_gpio_fun/brightness
```

- 将 GPIO23/26 恢复至 GPIO 模式

```shell
echo 0 | sudo tee /sys/class/leds/ext_usb_gpio_fun/brightness
```

## 键盘

原理图第 9 页展示了 TCA8418 矩阵键盘控制器，I2C 地址为 `0x34`；`G27_KB_INT` 将按键中断通知 CM0。内核驱动将矩阵键盘转换为标准 Linux 输入事件，因此应用无需直接扫描矩阵。

- 矩阵键盘和指示灯

![键盘及指示灯](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_08.png)

- 列出所有输入设备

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

- 查看各输入事件对应的设备名称

```shell
$ grep -H . /sys/class/input/event*/device/name
...
/sys/class/input/event3/device/name:tca8418c
```

- 列出事件设备节点

```shell
$ ls /dev/input/event*
/dev/input/event0  /dev/input/event1  /dev/input/event2  /dev/input/event3
```

- 监控按键事件

```shell
sudo evtest /dev/input/event3
```

> **注意：** `/dev/input/eventX` 的编号可能发生变化。请根据设备名称和支持的按键功能选择节点。使用 `sudo apt install evtest` 安装 `evtest`；若其他应用独占键盘，请在测试前释放它。

Caps Lock、Fn 等键盘指示灯由 M5IOE1 驱动，并在 `/sys/class/leds/` 下提供对应节点。

## 音频编解码器

原理图第 10 页展示了 ES8390 音频编解码器，I2C 地址为 `0x10`。音频数据通过 I2S 传输，`G24_SPK_EN` 控制扬声器功放。3.5 mm 插孔还支持耳机检测和麦克风通道切换。

- 音频编解码器、扬声器、耳机和麦克风

![音频编解码器](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_09.png)

- 列出 ALSA 声卡

```shell
$ cat /proc/asound/cards
 0 [ES8389Audio    ]: cardputerzero-a - ES8389-Audio
                      ES8389-Audio
```

- 列出播放设备

```shell
$ aplay -l
**** List of PLAYBACK Hardware Devices ****
card 0: ES8389Audio [ES8389-Audio], device 0: (null)-ES8389 HiFi ES8389 HiFi-0 [(null)-ES8389 HiFi ES8389 HiFi-0]
  Subdevices: 0/1
  Subdevice #0: subdevice #0
```

- 列出录音设备

```shell
$ arecord -l
**** List of CAPTURE Hardware Devices ****
card 0: ES8389Audio [ES8389-Audio], device 0: (null)-ES8389 HiFi ES8389 HiFi-0 [(null)-ES8389 HiFi ES8389 HiFi-0]
  Subdevices: 1/1
  Subdevice #0: subdevice #0
```

- 播放左右声道测试音

```shell
speaker-test -c 2 -t sine -l 1

speaker-test 1.2.14

Playback device is default
Stream parameters are 48000Hz, S16_LE, 2 channels
Sine wave rate is 440.0000Hz
...
```

- 录制 3 秒音频至临时文件

```shell
$ arecord -f S16_LE -r 48000 -c 2 -d 3 /tmp/audio-test.wav
Recording WAVE '/tmp/audio-test.wav' : Signed 16 bit Little Endian, Rate 48000 Hz, Stereo
```

- 播放录制的文件

```shell
$ aplay /tmp/audio-test.wav
```

耳机插入检测也以 Linux 输入事件的形式提供：

- 查找耳机检测设备，监控插拔事件

```shell
grep -n "ES8389-Audio Headphones" /proc/bus/input/devices

# 监控耳机插拔事件；将 eventX 替换为对应节点
sudo evtest /dev/input/eventX
```

> **注意：** 在 Raspberry Pi 上，应用层优先使用 PipeWire（兼容 PulseAudio/PJ），由 PipeWire 管理底层 ALSA。仅在需要极低延迟、独占设备或硬件控制时，才直接使用 ALSA。miniaudio 适用于跨平台播放、录音和解码；在 Linux 上可显式选择 ALSA 后端，或将其作为应用内部引擎，通过 PipeWire/PulseAudio 输出。应避免多个音频栈争用同一设备。建议尽早统一采样率、声道数和缓冲配置，再使用 `pw-top`、`pactl` 和 `alsamixer` 逐层排查延迟和设备问题。

## 外部接口概览

原理图第 11 页将外部接口集中展示，便于检查各接口的供电、保护器件和信号走线。

- USB-C、USB-A、RJ45、HDMI、摄像头、Grove 和 HAT BTB

![外部接口](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1243/C154-CardputerZERO_SCH_V0.6.1_20260702_page_10.png)

### 左侧 USB-C 和 USB-A

左侧 USB-C 和 USB-A 是由板载集线器提供的主机数据接口，二者共享 1 A 电流限制。USB-A 的 5 V 电源轨仅支持输出。

### RJ45

RJ45 接口连接板载 USB 以太网芯片，并配有链路状态指示灯。

### GROVE

Grove 接口可在 UART 与 I2C1 之间切换。根据原理图，`GROVE_SW` 为低电平时选择 UART，高电平时选择 I2C。`G17_GROVE_EN` 控制 Grove 5 V 供电，最大输出电流为 0.5 A。

```shell
# 查看当前 Grove 接口模式：0 为 UART，1 为 I2C
cat /sys/class/leds/grove_fun/brightness

# 查看当前 Grove 5 V 状态
cat /sys/class/leds/grove_5v_out/brightness

# 在 I2C 模式下扫描 I2C1
i2cdetect -y 1

# 在 UART 模式下查看串口参数
stty -F /dev/ttyS0
```

以下命令用于切换接口及电源，请在接口空闲时逐条执行：

```shell
# 切换至 UART 模式
echo 0 | sudo tee /sys/class/leds/grove_fun/brightness

# 切换至 I2C 模式
echo 1 | sudo tee /sys/class/leds/grove_fun/brightness

# 开启 Grove 5 V
echo 1 | sudo tee /sys/class/leds/grove_5v_out/brightness

# 关闭 Grove 5 V
echo 0 | sudo tee /sys/class/leds/grove_5v_out/brightness
```

### HDMI

HDMI 接口提供 TMDS 视频、DDC、CEC、HPD 热插拔检测和 5 V 电源。Linux DRM 会为其创建 `/sys/class/drm/card*-HDMI-*/` 目录。

```shell
# 列出 DRM 设备
ls -l /dev/dri

# 列出 HDMI 接口
ls -d /sys/class/drm/*HDMI*

# 检查 HDMI 是否已连接
cat /sys/class/drm/card0-HDMI-A-1/status

# 查看 HDMI 支持的分辨率
cat /sys/class/drm/card0-HDMI-A-1/modes

# 检查 HDMI 是否已启用
cat /sys/class/drm/card0-HDMI-A-1/enabled
```

DRM 显卡和接口名称可能有所不同，请先枚举 `/sys/class/drm`，再读取 `status`、`modes` 和 `enabled`。参考实现参见 `src/platform/hdmi_service.cpp`，HDMI 设备树覆盖文件参见 [m5stack-linux-dtoverlays](https://github.com/m5stack/m5stack-linux-dtoverlays)。

### 摄像头

摄像头接口通过 MIPI CSI 传输图像，并通过 I2C0 配置传感器。`CAM_3V3` 为摄像头提供电源。Linux 通过 Media Controller 和 libcamera 管理 CSI 摄像头。

```shell
# 列出视频设备节点
ls -l /dev/video*

# 列出 Media Controller 设备
ls -l /dev/media*

# 查看摄像头媒体拓扑
media-ctl -p

# 列出 V4L2 摄像头
v4l2-ctl --list-devices

# 列出摄像头支持的格式
v4l2-ctl --device /dev/video0 --list-formats-ext

# 列出 libcamera 检测到的 CSI 摄像头
libcamera-hello --list-cameras

# 查看摄像头 DMA Heap
ls -l /dev/dma_heap/default_cma_region
```

> **注意：** 在 Raspberry Pi 上，推荐使用 [libcamera](https://docs.libcamera.org/master/) 作为主要摄像头接口，它负责设备发现、传感器配置、ISP 和图像帧处理。

# lunart · 月相

> 终端里的月亮 — 动态渲染的 ASCII 月相图，支持 ANSI 色彩
> Terminal moon phase viewer with dynamically rendered ASCII art and ANSI colours

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue)](https://www.python.org/)
[![License MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

每颗像素都由 3-D 球体光照模型实时计算，没有预制模板，没有图片文件。晨昏线（terminator）过渡平滑自然，月亮居中显示在终端中，周围散布着星空背景。

Every pixel is lit by a real-time 3-D sphere lighting model — no pre-baked templates, no image files. The terminator line is smooth and the moon sits centered in your terminal with a field of background stars.

```
                              ======+++++++
                          ==========++++++++**+
                       ~~~~~~=======++++++********
                     ~~~~~~~~~=====++++++***********
                    ~~~~~~~~~~=====+++++********###**
                   ~~::~~~~~~~=====+++++******#######*
                  ~:::::~~~~~~=====+++++*****#########*
                 ~:::::::~~~~~=====+++++*****##########*
                 ::::::::~~~~~=====+++++*****###########
                 ::::::::~~~~~=====+++++*****###########
                 ::::::::~~~~~=====+++++*****###########
                 ::::::::~~~~~=====+++++*****###########
                 ~:::::::~~~~~=====+++++*****##########*
                  ~:::::~~~~~~=====+++++*****#########*
                   ~~::~~~~~~~=====+++++******#######*
                    ~~~~~~~~~~=====+++++********###**
                     ~~~~~~~~~=====++++++***********
                       ~~~~~~=======++++++********
                          ==========++++++++**+
                              ======+++++++
```

## 特性 · Features

| | |
|---|---|
| **动态渲染 Dynamic** | 3-D 球面光照逐像素计算亮度，晨昏线非预制，任意相位自然呈现 |
| **ANSI 色彩 Colours** | 日光面暖金色，暗面月光蓝，冷暖对比清晰 |
| **星空背景 Stars** | 月球周围散布淡灰色星点，基于日期种子确定分布 |
| **中英双语 i18n** | 月相名称同时显示中英文，日期显示周几 |
| **下一大相 Next** | 显示距离下一个新月/上弦/满月/下弦还有多少天 |
| **可定制 Configurable** | 日期、半径、颜色、星空均可通过命令行参数切换 |

## 用法 · Usage

```bash
python moon_phase.py                    # 今天 · today
python moon_phase.py -d 2026-12-25      # 指定日期 · specific date
python moon_phase.py -C                 # 无颜色 · no colours
python moon_phase.py -S                 # 无星空 · no stars
python moon_phase.py -r 16              # 更大的月亮（行半径）· larger moon
python moon_phase.py -d 2026-01-01 -r 14   # 组合使用 · combine
```

## 命令行参数 · CLI Options

| 参数 | 说明 |
|------|------|
| `-d, --date` | 日期 `YYYY-MM-DD`，默认今天 |
| `-C, --no-color` | 关闭 ANSI 颜色输出 |
| `-S, --no-stars` | 隐藏背景星空 |
| `-r, --radius` | 月球半径（行数），默认 12 |

## 原理 · How it works

**月相计算** — 从参考新月（2000-01-06 18:14 UTC）算起，除以朔望月 29.530588853 天，取小数部分得到相位（0=新月, 0.5=满月）。

The phase is calculated from the number of days since the reference new moon of 2000-01-06, using a synodic month of 29.530588853 days.

**渲染管线** — 对月球圆盘内的每个字符格点：

1. 计算该点的 3-D 球面法向量 `(x, y, √(R²−x²−y²))`
2. 与太阳方向 `(sin 2πp, 0, −cos 2πp)` 做点积得亮度
3. 叠加临边昏暗效应（球面边缘渐暗）
4. 将连续亮度映射到 9 级字符梯度

For each character cell inside the lunar disk：

1. Compute the 3-D surface normal `(x, y, √(R²−x²−y²))`
2. Dot it with the sun direction `(sin 2πp, 0, −cos 2πp)` for brightness
3. Apply limb darkening (edges recede into shadow)
4. Map continuous brightness to a 9-level character gradient

**字符梯度 · Character gradient：**  `'` `-` `:` `~` `=` `+` `*` `#` `%` `@`（暗 → 亮 / dark → bright）

## License

MIT

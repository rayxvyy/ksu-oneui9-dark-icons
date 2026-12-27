# One UI 9 & iOS 27 Icons

A KernelSU + Vector module for **Samsung One UI 9 (Android 17)** that applies **iOS 27 Light & Dark Liquid Glass** and **One UI 9 Dark** icons across **all apps** — including automatic Light/Dark adaptation for every newly downloaded 3rd-party app.

- **Author:** `rayxvyy`
- **License:** [MIT](LICENSE)

## Features

- **iOS 27 Auto (Light ↔ Dark):** Automatically switches between iOS 27 Light and iOS 27 Dark Liquid Glass icons when System Dark Mode toggles
- **Dedicated Styles:** `iOS 27 Auto`, `iOS 27 Dark`, `iOS 27 Light`, `One UI 9 Dark`, and `Stock (Off)`
- **iOS 27 4-Case 3rd-Party Auto-Adapt Engine:** Automatically adapts any installed or newly downloaded 3rd-party app icon (accent-tinted white glyphs on dark glass, colored glyphs on dark glass, dark-logo inversion, and safe Liquid Glass dimming for complex/game icons)
- **Offline KernelSU WebUI & Action Button:** Instant style switching and automatic One UI Home icon cache refresh (without touching your home screen layout)

## Requirements

- **Samsung One UI 9 / Android 17** (compatible with Android 14–17)
- **KernelSU** (or KernelSU-Next / APatch)
- **NeoZygisk** (or Zygisk Next / ReZygisk)
- **Vector** (or LSPosed)

## Installation

1. Download the latest `OneUI9-DarkIcons-KSU.zip` from [Releases](https://github.com/rayxvyy/ksu-oneui9-dark-icons/releases).
2. Flash the zip in **KernelSU Manager** and **reboot**.
3. Open **Vector Manager → Modules** and enable **One UI 9 & iOS 27 Dark Icons Engine** (`One UI Home`, `SystemUI`, and `Settings` are pre-selected).
4. Open the module's **WebUI** in **KernelSU Manager** and select your preferred style (`iOS 27 Auto`, `iOS 27 Dark`, `iOS 27 Light`, or `One UI 9 Dark`).

## Releases

- **1st Release (`v2.2.1`):** Initial working KernelSU + Vector dark icons release with One UI 9 Dark & iOS 27 Dark styles and all-apps dark engine.
- **2nd Release (`v3.0.0`):** Added iOS 27 Light & Dark Liquid Glass icons + templates, `iOS 27 Auto (Light ↔ Dark)` mode, and the 4-case iOS 27 3rd-party auto-adapt engine.

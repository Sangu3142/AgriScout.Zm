<p align="center"><img src="docs/images/agriscout_banner.png" alt="AgriScout.Zm: an offline AI robot that spots spoiled produce and dry soil for smallholder farmers" width="100%"></p>

# AgriScout.Zm — AI farm-scouting robot for smallholder farmers

**An offline AI farm robot that spots spoiled produce and dry soil early, so Zambian smallholder farmers waste less food, water and money.**

**Demo video:** https://youtu.be/OAJz-E7YD0I

<p align="center">
  <img src="docs/images/agriscout_robot.jpg" alt="The AgriScout.Zm robot on grass: a blue tracked chassis with a pan-tilt camera and wiring" width="260">
  <img src="docs/images/agriscout_scan.jpg" alt="Scanning produce" width="260">
  <img src="docs/images/agriscout_watering.jpg" alt="Automatic watering: a capacitive soil sensor in a potted plant while the pump in a bowl waters the soil" width="260">
</p>

## Recognition

- **1st Prize, UNILUS Tech Expo & Innovation Challenge 2026** (School of Technology & Engineering, University of Lusaka)
- Entered the **Zamtel–ZRA Innovation Challenge 2026** (Smart & Sustainable Zambia theme)

---

## Why AgriScout.Zm?

Agriculture supports the livelihoods of more than 70% of Zambians, yet most smallholder farmers still:

- **check crops on foot**, row by row, and easily miss early warning signs;
- **find spoiled tomatoes and peppers only at the market**, when the buyer marks the price down;
- **water by guesswork**, wasting water, fuel and labour, or losing crops in dry spells like the 2024 drought.

Imported precision-farming tools usually need internet. AgriScout.Zm is built from low-cost parts and works **completely offline**.

## What it does

- **Scout:** drives along the crop row by itself.
- **Detect:** camera and AI tell fresh from spoiled tomatoes and peppers, or say "Not sure".
- **Water:** soil sensor plus pump, short bursts that stop when the soil is wet.
- **Speak:** results in English, Nyanja or Bemba; runs fully offline.

| Feature | Description |
|---|---|
| **Row scouting** | Follows a crop row by itself using line sensors; stops for obstacles using an ultrasonic sensor |
| **Live video & control** | Drive the robot and move the pan-tilt camera from a laptop app or a phone browser |
| **AI produce check** | Classifies produce as fresh or spoiled tomato / pepper (or no produce) and recommends **Keep** or **Remove** |
| **Honest confidence** | Shows how sure it is, and says **"Not sure"** below 60% confidence instead of guessing |
| **Alerts on the robot** | Red light and three beeps when spoiled produce is found |
| **Climate sensing** | Temperature and humidity (DHT11) |
| **Soil moisture & auto-watering** | An Arduino reads soil moisture and runs a pump in short, safe bursts only when the soil is dry |
| **Three languages** | English, Nyanja or Bemba in the desktop app and result card; the phone page shows the soil status in the chosen language |
| **Offline** | Robot, laptop and phone talk over local Wi-Fi — no internet or mobile data needed |

**Languages note:** Nyanja and Bemba text are machine-translated drafts awaiting native-speaker review. Corrections are welcome.

## How it works

<p align="center">
  <img src="docs/images/system-diagram.png" alt="System diagram: the robot sends photos over Wi-Fi to the AI model on the laptop, results show in the app; an Arduino reads the soil sensor and drives the pump" width="720">
</p>

1. **Scout** — the robot drives along the crop row.
2. **Scan** — the camera photographs the produce; sensors read soil moisture, temperature and humidity.
3. **Diagnose** — a MobileNetV2 image model (trained by our team) classifies the photo and reports its confidence.
4. **Act** — the app shows the result and advice, the robot signals spoiled produce, and the Arduino waters dry soil.

## Results (AI model v7)

| | |
|---|---|
| **Model** | MobileNetV2 (transfer learning, PyTorch), exported to ONNX and run offline with OpenCV |
| **Classes** | background (no produce), pepper fresh, pepper spoiled, tomato fresh, tomato spoiled |
| **Dataset** | about 11,165 photos taken and labelled by our team, including about 2,000 outdoor photos |
| **Indoor accuracy** | **98.7% (515/522)** on a held-out test set the model never saw during training |
| **Outdoor accuracy** | **89% (134/150)** on a separate outdoor test set |
| **Iterations** | Seven model versions trained and compared; weak classes found with confusion matrices and fixed with targeted new photos |

The model file in this repo is v6 (98.9% on the same indoor test set). **v7 weights are not published.**
See [docs/RESULTS.md](docs/RESULTS.md) for details.

**Limitations (honestly stated):** tested indoors and on a garden lawn, not yet on a working farm; two crops only (tomatoes and peppers). The robot is not yet weatherproof. A field pilot is our next step.

## Hardware

| Part | Purpose |
|---|---|
| Yahboom G1 tracked tank chassis with BST-4WD expansion board | Movement, line sensors, ultrasonic sensor, LEDs, buzzer |
| Raspberry Pi 3B | Robot computer: camera, motors, sensors and web server |
| 2-DOF pan-tilt camera | Live video and produce photos |
| DHT11 sensor | Temperature and humidity |
| Arduino Uno + capacitive soil-moisture sensor (HW-390) + relay + 5 V pump | Soil reading and automatic watering (relay and pump on a separate battery) |
| Laptop (Windows) | Runs the AI model and the desktop app |

## Software

- **Robot (Raspberry Pi, Python):** Flask web server, motor and sensor control, phone control page
- **Desktop app (Windows, Python):** PySide6 GUI, live video, scan results, soil and climate readings
- **AI:** PyTorch training in Google Colab → ONNX model → offline inference on the laptop
- **Arduino (C++):** soil reading and pump control with safety limits
- **Languages:** English, Nyanja and Bemba text in `data/translations.json`

## Repository structure

```
robot/      Robot server and hardware code (runs on the Raspberry Pi)
desktop/    Desktop app (PySide6) and robot API client
scout/      AI classifier, result card, translations, photo capture and model evaluation tools
arduino/    Arduino sketches for soil reading, calibration and automatic watering
data/       Seed data and translations (English, Nyanja, Bemba)
tools/      Helper scripts (translation export/import, app icons)
models/     Trained ONNX model and labels
docs/       Images, results and documentation
tests/      Automated tests
```

## Getting started

### 1. Laptop (Windows)

```powershell
git clone https://github.com/Sangu3142/AgriScout.Zm.git
cd AgriScout.Zm
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

Start the desktop app: double-click `Start AgriScout.bat`, or run `.venv\Scripts\python desktop\gui.py`

### 2. Robot (Raspberry Pi)

Copy the `robot/` code to the Pi and start the robot server (it runs automatically at boot on our setup). Connect the laptop to the robot's Wi-Fi hotspot; the robot answers at `192.168.50.1:5000` (you can change it in the app window).

### 3. Arduino (watering)

Open `arduino/agriscout_soil/agriscout_soil.ino` in the Arduino IDE, upload it to the Uno, then plug the Uno into the Pi by USB.

The thresholds in the sketch were calibrated for a capacitive soil sensor v2.0 (HW-390). With any other sensor, run `arduino/soil_calibrate/soil_calibrate.ino` first and fill in your own readings.

Wiring: relay `IN → D7`, soil sensor `AO → A0`; relay and sensor power from the Uno's **5V** and **GND** (shared through a breadboard row). The pump is powered **only** from its own battery box through the relay's COM/NO contacts — never from the Uno or the Pi.

### 4. Train your own model (optional)

```powershell
# capture photos for one class (SPACE = 1 photo, Q = quit)
.venv\Scripts\python -m scout.capture --class tomato_spoiled --out dataset_new

# package the dataset for Google Colab
.venv\Scripts\python -m scout.zip_dataset

# evaluate a trained model on a held-out test set
.venv\Scripts\python -m scout.evaluate --model models\plant_model.onnx --save eval.txt testset
```

## Safety features (watering)

- Each pump burst runs for at most **8 seconds** and stops early as soon as the soil reads wet.
- The soil must read dry for 10 seconds in a row before a burst starts.
- After each burst it waits **30 seconds** for the water to soak in before checking again.
- It does **not** pump if the sensor is out of the soil (reading close to air) or the wiring looks faulty.
- It **locks out** after four bursts in a row that did not wet the soil (for example, an empty tank).
- The pump has a separate power supply from the electronics.

## Roadmap

- [ ] Field pilot with farmer co-operatives
- [ ] Version 2: a narrower robot sized for ~1 m farm rows, weatherproof and solar-charged, with AI on the robot itself (Raspberry Pi 5)
- [ ] Leaf-disease and pest detection on growing plants
- [ ] Soil-probe arm to map moisture across the whole field
- [ ] Smart zone irrigation (Wi-Fi boards, long-life capacitive sensors, valves)
- [ ] SMS alerts in Nyanja, Bemba and Tonga

## Team

| Name | Role |
|---|---|
| **Sangulukani Musukwa** | Team Lead — AI model, system integration, robot software |
| **Emmanuel Okoko** | Hardware & Sensors — soil sensing and automatic watering |
| **Chitundu Matambo** | Business & Impact — economic analysis and partnerships |
| **Temwani Zimba** | Field Research — farmer and market research, field testing |

Computer Science students, University of Lusaka. With thanks to our lecturers Hubert Nyabadza and Perry Longwani.

## Licence

Copyright © 2026 the AgriScout.Zm team. **All rights reserved.** You are welcome to read the code; please [contact us](#contact) for permission to use, copy or adapt it. See [LICENSE](LICENSE).

## Contact

Sangulukani Musukwa — [github.com/Sangu3142](https://github.com/Sangu3142) — sangulukanimusukwa367@gmail.com

We'd love to hear from farmers, co-operatives, partners and investors interested in a field pilot.

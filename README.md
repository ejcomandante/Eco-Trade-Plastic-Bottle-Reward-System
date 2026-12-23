
# ECO-TRADE: Plastic Bottle Reward System

An integrated plastic bottle recycling and reward system developed as a Computer Engineering project. Eco-Trade encourages responsible plastic waste disposal by allowing users to deposit plastic bottles, earn points, and exchange accumulated points for school supplies.

The integrated software combines a Python-based desktop application, a Django backend, QR-based transactions, randomized reward selection, and reward animations.

---

## Project Overview

Eco-Trade follows a bottle-to-points-to-reward process:

1. A user deposits plastic bottles into the system.
2. Each accepted bottle earns 1 point.
3. The system generates a QR receipt representing the accumulated points.
4. Users can scan their QR receipts to retrieve and accumulate their points.
5. Once the required points are reached, the user can claim a randomly selected school supply.
6. The system deducts the required points and preserves any remaining balance through a carry-over QR receipt.

### Reward System

The initial reward requirement is 5 points.

The system supports six approved rewards:

| No. | Reward | Selection Probability |
|---|---|---:|
| 1 | Pencil | 16.67% |
| 2 | Black Ballpen | 16.67% |
| 3 | Eraser | 16.67% |
| 4 | Sharpener | 16.67% |
| 5 | Correction Tape | 16.67% |
| 6 | Glue | 16.67% |

All six rewards must have available stock before a reward draw is allowed. This maintains equal selection probability.

The reward threshold and inventory are managed through the Sector 6 administration dashboard.

---

## System Architecture and Development Sectors

The integrated package currently contains the software responsibilities of Sectors 5, 6, and 7.

| Sector | Responsibility | Technology / Implementation |
|---|---|---|
| Sector 5 | Desktop Application and User Experience | Python, PySide6 |
| Sector 6 | QR Transactions, Database and Administration | Django, Django REST Framework, SQLite |
| Sector 7 | Random Reward Selection and Reward Animations | Python reward-selection service, MP4 animations |
| Sector 4 | Electronics and Hardware Integration | Pending physical integration |
| Sector 8 | Intelligent Bottle Recognition and Classification | Demo adapter; actual recognition integration pending |

### Sector 5 — Desktop Application

The desktop application provides the primary user interface.

Responsibilities include:
- Student-facing touchscreen interface.
- Bottle deposit workflow.
- QR receipt presentation and scanning interface.
- Points and reward workflow.
- Reward shuffle animation and result display.
- Dispensing screen.
- Communication with the Sector 6 backend.

Technology: Python and PySide6.

### Sector 6 — Backend and Administration

The backend manages the official system records and transactions.

Responsibilities include:
- QR receipt generation and validation.
- Signed QR payload verification.
- Bottle deposit and point records.
- Points accumulation and redemption.
- Carry-over receipt generation.
- Reward inventory management.
- Configurable reward point requirements.
- Django administration dashboard.

Technology: Django, Django REST Framework, and SQLite.

### Sector 7 — Reward Selection

Sector 7 provides the randomized reward-selection functionality.

Responsibilities include:
- Uniform random selection among the six approved rewards.
- Equal selection probability.
- Reward selection integration with Sector 5.
- Reward animation assets.

The corresponding MP4 animations are displayed by the Sector 5 desktop application.

Available approved-reward animations:
- Pencil
- Black Ballpen
- Eraser
- Sharpener
- Correction Tape

The supplied Sector 7 files do not contain a Glue animation. Glue therefore uses a text-based reveal.

The original Sector 7 source files, including its Raspberry Pi and ESP32 source code, are preserved in `sector7_source/`. They are retained for reference and future integration; they are not automatically connected to the current integrated runtime.

---

## Project Folder Structure

```text
Eco-Trade/
│
├── backend/ 
│   ├── manage.py
│   ├── requirements.txt
│   ├── core/
│   └── rewards/
│
├── desktop_app/
│   ├── main.py
│   ├── requirements.txt
│   ├── app/
│   ├── screens/
│   ├── services/
│   ├── config/
│   └── assets/
│       └── sector7_reward_videos/
│
├── sector7_source/
│   ├── pi/
│   └── esp32/
│
├── .gitignore
├── README.md
├── SECTOR_5_6_7_INTEGRATION_NOTES.md
└── ANIMATION_AND_CODE_REVIEW_REPORT.md
```

The backend and desktop application are maintained as separate applications with separate Python virtual environments.

---

## System Requirements

Recommended development environment:

- Windows 10 or Windows 11
- Python 3
- Visual Studio Code
- Git
- Internet connection for initial dependency installation

The project uses separate Python environments for the backend and desktop application to avoid dependency conflicts.

---

# Installation and Execution

## 1. Clone the Repository

Open a terminal in Visual Studio Code and execute:

```bash
git clone https://github.com/YOUR_USERNAME/Eco-Trade-Plastic-Bottle-Reward-System.git
```

Replace `YOUR_USERNAME` with the GitHub account that owns the repository.

Navigate to the project:

```bash
cd Eco-Trade-Plastic-Bottle-Reward-System
```

## 2. Install and Run Sector 6 — Backend

Open the first terminal in VS Code.

Navigate to the backend directory:

```powershell
cd backend
```

Create a virtual environment:

```powershell
py -3 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, execute:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Initialize the database:

```powershell
python manage.py migrate
```

Create an administrator account:

```powershell
python manage.py createsuperuser
```

Start the backend server:

```powershell
python manage.py runserver 127.0.0.1:8000
```

Keep this terminal running.

### Backend Addresses

| Service | Address |
|---|---|
| Django Website | http://127.0.0.1:8000/ |
| Django Admin Dashboard | http://127.0.0.1:8000/admin/ |

## 3. Configure the Backend

Open the Django Admin Dashboard:

http://127.0.0.1:8000/admin/

Log in using the superuser account.

Configure the following:

**Eco-Trade Settings**
- Points per accepted bottle: 1
- Minimum points required for a reward: 5

**Reward Inventory**

Make sure the following rewards exist and have available stock:

- Pencil
- Black Ballpen
- Eraser
- Sharpener
- Correction Tape
- Glue

For initial testing, each reward can be configured with 10 units of stock.

The reward draw remains paused if any of the six approved rewards has zero available stock.

## 4. Install and Run Sector 5 — Desktop Application

Open a second terminal in VS Code.

Navigate to the desktop application directory:

```powershell
cd desktop_app
```

Create a separate virtual environment:

```powershell
py -3 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Run the application:

```powershell
python main.py
```

The Eco-Trade desktop application should now launch.

**Important:** Start the Sector 6 backend before launching the desktop application.

The supplied desktop configuration uses:

```text
http://127.0.0.1:8000
```

The configuration file is located at:

```text
desktop_app/config/settings.json
```

---

## Running the Integrated System

The current integrated software requires two running terminals.

| Terminal | Application | Command |
|---|---|---|
| Terminal 1 | Sector 6 Backend | `python manage.py runserver 127.0.0.1:8000` |
| Terminal 2 | Sector 5 Desktop Application | `python main.py` |

Sector 7's reward-selection functionality is integrated into the desktop application and does not require a separate server for the current workflow.

---

## QR Receipt and Points Workflow

The system uses QR receipts to preserve and retrieve accumulated points.

Example:

| Transaction | Points |
|---|---:|
| First bottle deposit | 1 |
| Second bottle deposit | 1 |
| Third bottle deposit | 1 |
| First QR receipt | 3 |
| Later deposit | 2 |
| Accumulated balance | 5 |
| Reward redemption | -5 |
| Remaining balance | 0 |

If a user has 7 points and claims a reward requiring 5 points, the remaining 2 points are preserved through a carry-over QR receipt.

The desktop QR scanner field accepts a complete signed QR payload. A compatible USB QR scanner operating in keyboard mode can enter the payload into the field.

---

## Testing the System

After starting both applications, perform the following checks:

1. Confirm that the backend server is running.
2. Open the Django Admin Dashboard.
3. Confirm that the system settings are correct.
4. Confirm that all six approved rewards have available stock.
5. Launch the desktop application.
6. Test the bottle deposit workflow.
7. Generate a QR receipt.
8. Scan or enter the complete signed QR payload.
9. Confirm that the points are retrieved correctly.
10. Accumulate at least 5 points.
11. Test the randomized reward selection.
12. Verify that the corresponding reward animation is displayed.
13. Confirm that the remaining points are preserved after redemption.

---

## Current Integration Status and Limitations

The current package is an integrated software prototype, not yet a fully operational physical recycling machine.

| Component | Current Status |
|---|---|
| Sector 5 Desktop Application | Implemented |
| Sector 6 Backend and Database | Implemented |
| QR Receipt Generation | Integrated |
| QR Receipt Validation | Integrated |
| Points Accumulation | Integrated |
| Reward Inventory Management | Integrated |
| Sector 7 Random Reward Selection | Integrated |
| Sector 7 Reward Animations | Integrated |
| Sector 4 Physical Hardware Communication | Pending |
| Physical Thermal Printer | Not connected |
| Camera-Based QR Scanning | Pending |
| Physical Reward Dispensing | Not connected |
| Sector 8 Intelligent Bottle Recognition | Demo implementation; actual integration pending |

Additional notes:

- Bottle acceptance and certain hardware-related actions are simulated.
- The current desktop application does not directly control physical motors or dispensing mechanisms.
- A USB QR scanner in keyboard mode can be used; camera-based QR scanning requires further hardware integration.
- Actual MP4 playback depends on local Qt Multimedia and codec support.
- The original Sector 7 Raspberry Pi and ESP32 source files are preserved but are not automatically running as part of this integration.
- Production deployment will require additional hardware testing, transaction safeguards, and physical dispensing confirmation.

---

## Development Notes

The project uses a modular structure to separate the user interface, backend services, workflow logic, and hardware-related integration.

Key integration files include:

```text
desktop_app/services/sector6_interface.py
desktop_app/services/sector7_interface.py
desktop_app/app/workflow_controller.py
```

The Sector 6 backend remains the official source of truth for points, receipts, reward inventory, and redemption records.

Sector 7 handles reward selection, while Sector 5 presents the selected result to the user.

---

## Data and Security Notes

This repository is intended to contain project source code and required assets, not local transaction data.

- Local SQLite database files should not be committed.
- Python virtual environments should not be committed.
- Passwords, secret keys, API tokens, and other credentials must not be uploaded.
- Generated QR receipts and temporary files should not be committed.
- Django migration files must be preserved because they define the database structure.
- Each developer should create their own local database and administrator account.

Do not use the development configuration as a production security configuration.

---

## Project Purpose

Eco-Trade aims to encourage environmental responsibility by connecting plastic bottle recycling with a simple reward-based system.

By combining software, electronics, database management, QR technology, and automated reward selection, the project demonstrates how Computer Engineering concepts can be applied to a practical school-based recycling solution.

**Project:** ECO-TRADE: Plastic Bottle Reward System  
**Development:** Computer Engineering Project  
**Integrated Sectors:** 5, 6, and 7
